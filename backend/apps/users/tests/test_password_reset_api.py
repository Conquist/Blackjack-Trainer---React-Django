"""Recuperar la contraseña por email: enlace con token de un solo uso que caduca en 1 hora
(PasswordResetTokenGenerator de Django). Los emails se leen de mail.outbox."""

import re
from datetime import datetime, timedelta

import pytest
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db

FORGOT = "/api/users/password/forgot/"
RESET = "/api/users/password/reset/"
LOGIN = "/api/users/login/"
ME = "/api/users/me/"

OLD = "una-clave-larga-123"
NEW = "nueva-mesa-verde-77"
FRONTEND = "https://bjt.example"
FORGOT_DETAIL = "Si el email corresponde a una cuenta, te hemos enviado un enlace para restablecer la contraseña."
INVALID_DETAIL = "El enlace no es válido o ha caducado. Pide uno nuevo."


@pytest.fixture(autouse=True)
def frontend_url(settings):
    settings.FRONTEND_URL = FRONTEND


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def jugador(make_user):
    return make_user(username="sandro", email="sandro@example.com", password=OLD)


def link_parts(message):
    match = re.search(rf"{re.escape(FRONTEND)}/restablecer/([^/\s]+)/([^/\s]+)", message.body)
    assert match, message.body
    return match.group(1), match.group(2)


def forgot(client, email="sandro@example.com"):
    return client.post(FORGOT, {"email": email}, format="json")


def reset(client, uid, token, password=NEW):
    return client.post(RESET, {"uid": uid, "token": token, "password": password}, format="json")


def can_login(client, password):
    r = client.post(LOGIN, {"identifier": "sandro", "password": password}, format="json")
    return r.status_code == 200


class TestOlvideMiContrasena:
    def test_envia_un_email_en_espanol_con_el_enlace(self, client, jugador):
        r = forgot(client)

        assert r.status_code == 200
        assert r.json()["detail"] == FORGOT_DETAIL
        assert len(mail.outbox) == 1
        message = mail.outbox[0]
        assert message.to == ["sandro@example.com"]
        assert "Restablece tu contraseña" in message.subject
        assert "1 hora" in message.body
        link_parts(message)

    def test_email_sin_distinguir_mayusculas(self, client, jugador):
        forgot(client, "SANDRO@Example.com")
        assert mail.outbox[0].to == ["sandro@example.com"]

    def test_email_inexistente_responde_igual_y_no_envia_nada(self, client, jugador):
        existe = forgot(client)
        mail.outbox.clear()
        no_existe = forgot(client, "nadie@example.com")

        assert existe.status_code == no_existe.status_code == 200
        assert existe.json() == no_existe.json()
        assert existe.content == no_existe.content
        assert mail.outbox == []

    def test_cuenta_sin_activar_responde_igual_y_no_envia_nada(self, client, make_user):
        make_user(email="pendiente@example.com", is_active=False)

        r = forgot(client, "pendiente@example.com")

        assert r.status_code == 200
        assert r.json()["detail"] == FORGOT_DETAIL
        assert mail.outbox == []

    def test_email_con_formato_invalido(self, client):
        r = forgot(client, "no-es-un-email")
        assert r.status_code == 400
        assert "email" in r.json()

    def test_exige_csrf(self):
        strict = APIClient(enforce_csrf_checks=True)
        assert strict.post(FORGOT, {"email": "a@example.com"}, format="json").status_code == 403


class TestNuevaContrasena:
    def test_flujo_completo(self, client, jugador):
        forgot(client)
        uid, token = link_parts(mail.outbox[0])

        r = reset(client, uid, token)

        assert r.status_code == 200
        assert "Ya puedes iniciar sesión" in r.json()["detail"]
        jugador.refresh_from_db()
        assert jugador.check_password(NEW)
        assert not can_login(client, OLD)
        assert can_login(client, NEW)

    def test_cambiar_la_contrasena_no_inicia_sesion(self, client, jugador):
        forgot(client)
        reset(client, *link_parts(mail.outbox[0]))
        assert client.get(ME).status_code == 401

    def test_cierra_las_sesiones_abiertas_con_la_contrasena_vieja(self, jugador):
        abierta = APIClient()
        abierta.force_login(jugador)
        assert abierta.get(ME).status_code == 200

        client = APIClient()
        forgot(client)
        reset(client, *link_parts(mail.outbox[0]))

        assert abierta.get(ME).status_code == 401

    def test_token_reutilizado_no_vale(self, client, jugador):
        forgot(client)
        uid, token = link_parts(mail.outbox[0])
        assert reset(client, uid, token).status_code == 200

        r = reset(client, uid, token, password="otra-mesa-roja-88")

        assert r.status_code == 400
        assert r.json() == {"detail": INVALID_DETAIL, "code": "invalid_token"}
        jugador.refresh_from_db()
        assert jugador.check_password(NEW)

    def test_token_caducado_no_vale(self, client, jugador, monkeypatch):
        hace_mas_de_una_hora = datetime.now() - timedelta(hours=1, minutes=1)
        monkeypatch.setattr(default_token_generator, "_now", lambda: hace_mas_de_una_hora)
        forgot(client)
        monkeypatch.undo()
        uid, token = link_parts(mail.outbox[0])

        r = reset(client, uid, token)

        assert r.status_code == 400
        assert r.json()["code"] == "invalid_token"
        jugador.refresh_from_db()
        assert jugador.check_password(OLD)

    def test_token_de_hace_menos_de_una_hora_vale(self, client, jugador, monkeypatch):
        hace_59_minutos = datetime.now() - timedelta(minutes=59)
        monkeypatch.setattr(default_token_generator, "_now", lambda: hace_59_minutos)
        forgot(client)
        monkeypatch.undo()

        assert reset(client, *link_parts(mail.outbox[0])).status_code == 200

    @pytest.mark.parametrize("cambio", ["token", "uid_de_otro", "uid_basura", "vacios"])
    def test_enlace_manipulado_no_vale(self, client, jugador, make_user, cambio):
        otro = make_user(password=OLD)
        forgot(client)
        uid, token = link_parts(mail.outbox[0])
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode

        uid, token = {
            "token": (uid, token[:-3] + "zzz"),
            "uid_de_otro": (urlsafe_base64_encode(force_bytes(otro.pk)), token),
            "uid_basura": ("%%%", token),
            "vacios": ("", ""),
        }[cambio]

        r = reset(client, uid, token)

        assert r.status_code == 400
        jugador.refresh_from_db()
        otro.refresh_from_db()
        assert jugador.check_password(OLD)
        assert otro.check_password(OLD)

    @pytest.mark.parametrize(
        "password,mensaje",
        [
            ("corta1", "demasiado corta"),
            ("12345678901", "completamente numérica"),
            ("password123", "demasiado común"),
            ("sandro2026", "demasiado similar"),
        ],
    )
    def test_contrasena_debil_rechazada_con_los_validadores_de_django(self, client, jugador, password, mensaje):
        forgot(client)
        uid, token = link_parts(mail.outbox[0])

        r = reset(client, uid, token, password=password)

        assert r.status_code == 400
        assert any(mensaje in m for m in r.json()["password"]), r.json()
        jugador.refresh_from_db()
        assert jugador.check_password(OLD)
        # El enlace sigue sirviendo para elegir una contraseña válida.
        assert reset(client, uid, token).status_code == 200

    def test_falta_la_contrasena(self, client, jugador):
        forgot(client)
        uid, token = link_parts(mail.outbox[0])
        r = client.post(RESET, {"uid": uid, "token": token}, format="json")
        assert r.status_code == 400
        assert "password" in r.json()

    def test_exige_csrf(self):
        strict = APIClient(enforce_csrf_checks=True)
        assert strict.post(RESET, {"uid": "x", "token": "y", "password": NEW}, format="json").status_code == 403
