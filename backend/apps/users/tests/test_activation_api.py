"""Verificación de email: el registro crea la cuenta inactiva y envía un enlace de activación
firmado que caduca a las 24 h. Los emails se leen de mail.outbox (backend locmem de los tests)."""

import re
import time

import pytest
from django.contrib.auth import get_user_model
from django.core import mail
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db

REGISTER = "/api/users/register/"
LOGIN = "/api/users/login/"
ME = "/api/users/me/"
ACTIVATE = "/api/users/activate/"
RESEND = "/api/users/activation/resend/"
CSRF = "/api/users/csrf/"

PASSWORD = "mesa-verde-2026"
FRONTEND = "https://bjt.example"
DAY = 24 * 60 * 60

RESEND_DETAIL = "Si hay una cuenta pendiente de activar con ese email, te hemos enviado un enlace nuevo."


@pytest.fixture(autouse=True)
def frontend_url(settings):
    settings.FRONTEND_URL = FRONTEND


@pytest.fixture
def client():
    return APIClient()


def register(client, **overrides):
    data = {
        "username": "contador21",
        "email": "contador21@example.com",
        "password": PASSWORD,
        "experience_level": "counter",
        "accept_terms": True,
    }
    data.update(overrides)
    return client.post(REGISTER, data, format="json")


def token_from(message):
    match = re.search(rf"{re.escape(FRONTEND)}/activar/(\S+)", message.body)
    assert match, message.body
    return match.group(1)


def last_token():
    return token_from(mail.outbox[-1])


def at_time(monkeypatch, offset_seconds):
    """Cambia la hora que ve la firma (time.time) para emitir un enlace en el pasado."""
    real = time.time
    monkeypatch.setattr(time, "time", lambda: real() + offset_seconds)
    return lambda: monkeypatch.setattr(time, "time", real)


def activate(client, token):
    return client.post(ACTIVATE, {"token": token}, format="json")


def usuario():
    return get_user_model().objects.get(username="contador21")


class TestRegistroInactivo:
    def test_el_usuario_nuevo_se_crea_inactivo(self, client):
        assert register(client).status_code == 201
        assert usuario().is_active is False

    def test_el_registro_no_inicia_sesion(self, client):
        register(client)
        assert client.get(ME).status_code == 401

    def test_envia_un_email_en_espanol_con_el_enlace_de_activacion(self, client):
        register(client)

        assert len(mail.outbox) == 1
        message = mail.outbox[0]
        assert message.to == ["contador21@example.com"]
        assert "Activa tu cuenta" in message.subject
        assert "contador21" in message.body
        assert "24 horas" in message.body
        assert f"{FRONTEND}/activar/" in message.body

    def test_registro_fallido_no_envia_email(self, client):
        register(client, password="corta1")
        assert mail.outbox == []


class TestActivacion:
    def test_token_valido_activa_la_cuenta(self, client):
        register(client)

        r = activate(client, last_token())

        assert r.status_code == 200
        assert "activada" in r.json()["detail"]
        assert usuario().is_active is True

    def test_activar_no_inicia_sesion(self, client):
        register(client)
        activate(client, last_token())
        assert client.get(ME).status_code == 401

    def test_tras_activar_se_puede_entrar(self, client):
        register(client)
        activate(client, last_token())

        r = client.post(LOGIN, {"identifier": "contador21", "password": PASSWORD}, format="json")
        assert r.status_code == 200

    def test_token_caducado_no_activa(self, client, monkeypatch):
        restore = at_time(monkeypatch, -(DAY + 60))
        register(client)
        restore()

        r = activate(client, last_token())

        assert r.status_code == 400
        assert r.json()["code"] == "expired"
        assert "caducado" in r.json()["detail"]
        assert usuario().is_active is False

    def test_token_de_hace_menos_de_24_horas_sigue_valiendo(self, client, monkeypatch):
        restore = at_time(monkeypatch, -(DAY - 60))
        register(client)
        restore()

        assert activate(client, last_token()).status_code == 200

    @pytest.mark.parametrize("cambio", ["firma", "usuario", "basura", "vacio"])
    def test_token_manipulado_no_activa(self, client, make_user, cambio):
        otro = make_user(is_active=False)
        register(client)
        token = last_token()
        manipulado = {
            "firma": token[:-2] + ("aa" if not token.endswith("aa") else "bb"),
            "usuario": token.replace(token.split(":")[0], str(otro.pk), 1),
            "basura": "no-es-un-token",
            "vacio": "",
        }[cambio]

        r = activate(client, manipulado)

        assert r.status_code == 400
        assert usuario().is_active is False
        otro.refresh_from_db()
        assert otro.is_active is False

    def test_token_de_un_usuario_borrado_no_vale(self, client):
        register(client)
        token = last_token()
        usuario().delete()

        r = activate(client, token)
        assert r.status_code == 400
        assert r.json()["code"] == "invalid"

    def test_un_token_no_se_puede_reutilizar(self, client):
        register(client)
        token = last_token()
        assert activate(client, token).status_code == 200

        r = activate(client, token)

        assert r.status_code == 400
        assert r.json()["code"] == "used"

    def test_el_token_de_activacion_no_sirve_para_otra_cosa(self, client):
        # Un valor firmado con otra sal (p. ej. una cookie firmada) no activa cuentas.
        from django.core import signing

        register(client)
        falso = signing.dumps(usuario().pk)
        assert activate(client, falso).status_code == 400

    def test_activar_exige_csrf(self, make_user):
        strict = APIClient(enforce_csrf_checks=True)
        assert strict.post(ACTIVATE, {"token": "x"}, format="json").status_code == 403


class TestLoginSinActivar:
    def test_login_bloqueado_con_mensaje_claro(self, client):
        register(client)

        r = client.post(LOGIN, {"identifier": "contador21", "password": PASSWORD}, format="json")

        assert r.status_code == 400
        body = r.json()
        assert body["code"] == "inactive"
        assert body["non_field_errors"] == [
            "Tu cuenta aún no está activada. Revisa tu correo y abre el enlace de activación."
        ]
        assert client.get(ME).status_code == 401

    def test_tambien_entrando_con_el_email(self, client):
        register(client)
        r = client.post(LOGIN, {"identifier": "CONTADOR21@example.com", "password": PASSWORD}, format="json")
        assert r.json()["code"] == "inactive"

    def test_con_contrasena_incorrecta_no_revela_que_la_cuenta_existe(self, client):
        register(client)

        mala = client.post(LOGIN, {"identifier": "contador21", "password": "otra-clave-999"}, format="json")
        nadie = client.post(LOGIN, {"identifier": "nadie", "password": "otra-clave-999"}, format="json")

        assert mala.status_code == nadie.status_code == 400
        assert mala.json() == nadie.json()
        assert "code" not in mala.json()


class TestReenvio:
    def test_reenvia_un_enlace_que_funciona(self, client):
        register(client)
        mail.outbox.clear()

        r = client.post(RESEND, {"email": "contador21@example.com"}, format="json")

        assert r.status_code == 200
        assert r.json()["detail"] == RESEND_DETAIL
        assert len(mail.outbox) == 1
        assert activate(client, last_token()).status_code == 200
        assert usuario().is_active is True

    def test_reenvio_sin_distinguir_mayusculas(self, client):
        register(client)
        mail.outbox.clear()
        client.post(RESEND, {"email": "Contador21@EXAMPLE.com"}, format="json")
        assert mail.outbox[0].to == ["contador21@example.com"]

    def test_reenvio_renueva_la_caducidad(self, client, monkeypatch):
        restore = at_time(monkeypatch, -(DAY + 60))
        register(client)
        restore()
        assert activate(client, last_token()).json()["code"] == "expired"

        client.post(RESEND, {"email": "contador21@example.com"}, format="json")
        assert activate(client, last_token()).status_code == 200

    def test_misma_respuesta_si_el_email_no_existe_y_no_envia_nada(self, client):
        register(client)
        mail.outbox.clear()

        existe = client.post(RESEND, {"email": "contador21@example.com"}, format="json")
        no_existe = client.post(RESEND, {"email": "nadie@example.com"}, format="json")

        assert existe.status_code == no_existe.status_code == 200
        assert existe.json() == no_existe.json()
        assert len(mail.outbox) == 1

    def test_misma_respuesta_si_la_cuenta_ya_esta_activa_y_no_envia_nada(self, client, make_user):
        make_user(email="activa@example.com")

        r = client.post(RESEND, {"email": "activa@example.com"}, format="json")

        assert r.status_code == 200
        assert r.json()["detail"] == RESEND_DETAIL
        assert mail.outbox == []

    def test_email_con_formato_invalido(self, client):
        r = client.post(RESEND, {"email": "no-es-un-email"}, format="json")
        assert r.status_code == 400
        assert "email" in r.json()

    def test_reenvio_exige_csrf(self):
        strict = APIClient(enforce_csrf_checks=True)
        assert strict.post(RESEND, {"email": "a@example.com"}, format="json").status_code == 403
