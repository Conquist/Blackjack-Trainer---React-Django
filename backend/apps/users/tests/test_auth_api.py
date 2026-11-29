"""API de registro, inicio y cierre de sesión (autenticación por sesión de Django)."""

from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.users.models import BalanceTransaction

pytestmark = pytest.mark.django_db

REGISTER = "/api/users/register/"
LOGIN = "/api/users/login/"
LOGOUT = "/api/users/logout/"
ME = "/api/users/me/"
CSRF = "/api/users/csrf/"

PASSWORD = "una-clave-larga-123"


@pytest.fixture
def client():
    return APIClient()


def register_payload(**overrides):
    data = {
        "username": "contador21",
        "email": "contador21@example.com",
        "password": "mesa-verde-2026",
        "experience_level": "counter",
        "accept_terms": True,
    }
    data.update(overrides)
    return data


# ---------------------------------------------------------------- registro


class TestRegistro:
    def test_registro_valido_crea_usuario_con_saldo_inicial(self, client):
        r = client.post(REGISTER, register_payload(), format="json")

        assert r.status_code == 201
        body = r.json()
        assert body["username"] == "contador21"
        assert body["email"] == "contador21@example.com"
        assert body["experience_level"] == "counter"
        assert Decimal(body["virtual_balance"]) == Decimal("1000.00")

        user = get_user_model().objects.get(username="contador21")
        assert user.check_password("mesa-verde-2026")
        assert user.experience_level == "counter"

    def test_registro_anota_el_movimiento_de_saldo_inicial(self, client):
        client.post(REGISTER, register_payload(), format="json")

        user = get_user_model().objects.get(username="contador21")
        movimientos = list(user.balance_transactions.all())
        assert len(movimientos) == 1
        assert movimientos[0].kind == BalanceTransaction.Kind.INITIAL
        assert movimientos[0].amount == Decimal("1000.00")
        assert movimientos[0].balance_after == Decimal("1000.00")

    def test_registro_no_inicia_sesion(self, client):
        # Cambio de requisito (sprint 2, fase 3): hay que activar la cuenta por email antes
        # de entrar. La activación se prueba en test_activation_api.py.
        r = client.post(REGISTER, register_payload(), format="json")

        assert r.status_code == 201
        assert client.get(ME).status_code == 401

    def test_la_respuesta_no_incluye_la_contrasena(self, client):
        r = client.post(REGISTER, register_payload(), format="json")
        assert "password" not in r.json()
        assert "mesa-verde-2026" not in r.content.decode()

    def test_nivel_de_experiencia_por_defecto_si_no_se_indica(self, client):
        data = register_payload()
        del data["experience_level"]
        r = client.post(REGISTER, data, format="json")
        assert r.status_code == 201
        assert r.json()["experience_level"] == "basic"

    @pytest.mark.parametrize("campo", ["username", "email", "password"])
    def test_campo_obligatorio(self, client, campo):
        data = register_payload()
        del data[campo]
        r = client.post(REGISTER, data, format="json")
        assert r.status_code == 400
        assert campo in r.json()

    def test_email_vacio_no_vale(self, client):
        r = client.post(REGISTER, register_payload(email=""), format="json")
        assert r.status_code == 400
        assert "email" in r.json()

    def test_email_con_formato_invalido(self, client):
        r = client.post(REGISTER, register_payload(email="no-es-un-email"), format="json")
        assert r.status_code == 400
        assert "email" in r.json()

    def test_nivel_de_experiencia_invalido(self, client):
        r = client.post(REGISTER, register_payload(experience_level="experto"), format="json")
        assert r.status_code == 400
        assert "experience_level" in r.json()

    @pytest.mark.parametrize("valor", [False, None])
    def test_hay_que_aceptar_los_terminos(self, client, valor):
        data = register_payload(accept_terms=valor)
        if valor is None:
            del data["accept_terms"]
        r = client.post(REGISTER, data, format="json")
        assert r.status_code == 400
        assert "accept_terms" in r.json()
        assert not get_user_model().objects.filter(username="contador21").exists()

    def test_email_duplicado(self, client, make_user):
        make_user(email="contador21@example.com")
        r = client.post(REGISTER, register_payload(), format="json")
        assert r.status_code == 400
        assert "email" in r.json()

    def test_email_duplicado_con_otras_mayusculas(self, client, make_user):
        make_user(email="contador21@example.com")
        r = client.post(REGISTER, register_payload(email="Contador21@EXAMPLE.com"), format="json")
        assert r.status_code == 400
        assert "email" in r.json()

    def test_nombre_de_usuario_duplicado(self, client, make_user):
        make_user(username="contador21")
        r = client.post(REGISTER, register_payload(), format="json")
        assert r.status_code == 400
        assert "username" in r.json()

    @pytest.mark.parametrize(
        "password",
        [
            "corta1",  # menos de 8 caracteres
            "password",  # demasiado común
            "83920174615",  # solo números
            "contador21x",  # demasiado parecida al nombre de usuario
        ],
    )
    def test_contrasena_debil(self, client, password):
        r = client.post(REGISTER, register_payload(password=password), format="json")
        assert r.status_code == 400
        assert "password" in r.json()
        assert not get_user_model().objects.filter(username="contador21").exists()

    def test_registro_fallido_no_inicia_sesion(self, client):
        client.post(REGISTER, register_payload(password="corta1"), format="json")
        assert client.get(ME).status_code == 401


# ------------------------------------------------------------------- login


class TestLogin:
    @pytest.fixture
    def jugador(self, make_user):
        return make_user(username="sandro", email="sandro@example.com", password=PASSWORD)

    def test_login_con_nombre_de_usuario(self, client, jugador):
        r = client.post(LOGIN, {"identifier": "sandro", "password": PASSWORD}, format="json")
        assert r.status_code == 200
        assert r.json()["username"] == "sandro"
        assert client.get(ME).status_code == 200

    def test_login_con_email(self, client, jugador):
        r = client.post(
            LOGIN, {"identifier": "sandro@example.com", "password": PASSWORD}, format="json"
        )
        assert r.status_code == 200
        assert r.json()["username"] == "sandro"

    def test_login_con_email_en_otras_mayusculas(self, client, jugador):
        r = client.post(
            LOGIN, {"identifier": "Sandro@Example.COM", "password": PASSWORD}, format="json"
        )
        assert r.status_code == 200

    def test_contrasena_incorrecta_y_usuario_inexistente_dan_el_mismo_error(self, client, jugador):
        mala = client.post(LOGIN, {"identifier": "sandro", "password": "otra-cosa-99"}, format="json")
        nadie = client.post(LOGIN, {"identifier": "fantasma", "password": PASSWORD}, format="json")

        assert mala.status_code == 400
        assert nadie.status_code == 400
        assert mala.json() == nadie.json()
        assert client.get(ME).status_code == 401

    def test_usuario_inactivo_no_puede_entrar(self, client, jugador):
        jugador.is_active = False
        jugador.save()
        r = client.post(LOGIN, {"identifier": "sandro", "password": PASSWORD}, format="json")
        assert r.status_code == 400
        assert client.get(ME).status_code == 401

    @pytest.mark.parametrize("campo", ["identifier", "password"])
    def test_campos_obligatorios(self, client, jugador, campo):
        data = {"identifier": "sandro", "password": PASSWORD}
        del data[campo]
        r = client.post(LOGIN, data, format="json")
        assert r.status_code == 400
        assert campo in r.json()

    def test_sin_recordarme_la_sesion_caduca_al_cerrar_el_navegador(self, client, jugador):
        r = client.post(
            LOGIN, {"identifier": "sandro", "password": PASSWORD, "remember": False}, format="json"
        )
        assert r.status_code == 200
        assert client.session.get_expire_at_browser_close() is True

    def test_con_recordarme_la_sesion_persiste(self, client, jugador):
        r = client.post(
            LOGIN, {"identifier": "sandro", "password": PASSWORD, "remember": True}, format="json"
        )
        assert r.status_code == 200
        assert client.session.get_expire_at_browser_close() is False


# --------------------------------------------------------- me y logout


class TestMeYLogout:
    def test_me_sin_sesion_da_401(self, client):
        assert client.get(ME).status_code == 401

    def test_me_devuelve_los_datos_del_usuario(self, client, make_user):
        u = make_user(username="sandro", email="sandro@example.com", experience_level="none")
        client.force_login(u)

        r = client.get(ME)
        assert r.status_code == 200
        body = r.json()
        assert body == {
            "id": u.id,
            "username": "sandro",
            "email": "sandro@example.com",
            "experience_level": "none",
            "virtual_balance": "1000.00",
        }

    def test_me_refleja_el_saldo_actual(self, client, user):
        user.virtual_balance = Decimal("250.50")
        user.save()
        client.force_login(user)
        assert client.get(ME).json()["virtual_balance"] == "250.50"

    def test_logout_sin_sesion_da_401(self, client):
        assert client.post(LOGOUT).status_code == 401

    def test_logout_cierra_la_sesion(self, client, user):
        client.force_login(user)
        r = client.post(LOGOUT)
        assert r.status_code == 204
        assert client.get(ME).status_code == 401


# --------------------------------------------------------------------- CSRF


class TestCsrf:
    @pytest.fixture
    def strict_client(self):
        return APIClient(enforce_csrf_checks=True)

    def test_endpoint_csrf_entrega_la_cookie(self, strict_client):
        r = strict_client.get(CSRF)
        assert r.status_code == 200
        assert "csrftoken" in r.cookies

    def test_login_sin_token_csrf_se_rechaza(self, strict_client, make_user):
        make_user(username="sandro", password=PASSWORD)
        r = strict_client.post(LOGIN, {"identifier": "sandro", "password": PASSWORD}, format="json")
        assert r.status_code == 403

    def test_login_con_token_csrf_funciona(self, strict_client, make_user):
        make_user(username="sandro", password=PASSWORD)
        token = strict_client.get(CSRF).cookies["csrftoken"].value
        r = strict_client.post(
            LOGIN,
            {"identifier": "sandro", "password": PASSWORD},
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )
        assert r.status_code == 200

    def test_logout_sin_token_csrf_se_rechaza(self, strict_client, user):
        strict_client.force_login(user)
        assert strict_client.post(LOGOUT).status_code == 403
        assert strict_client.get(ME).status_code == 200
