"""CSRF detrás de un proxy con HTTPS: el proxy de fuera termina TLS y avisa con
X-Forwarded-Proto: https; Django tiene que tratar la petición como segura y aceptar el Origin
https del dominio público."""

import pytest
from django.test import RequestFactory, override_settings
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db

LOGIN = "/api/users/login/"
CSRF = "/api/users/csrf/"
PASSWORD = "una-clave-larga-123"
DOMINIO = "blackjack.example.com"


@pytest.fixture
def client():
    return APIClient(enforce_csrf_checks=True)


@pytest.fixture
def jugador(make_user):
    return make_user(username="sandro", password=PASSWORD)


def login_https(client, origin, host="testserver"):
    token = client.get(CSRF, HTTP_HOST=host).cookies["csrftoken"].value
    return client.post(
        LOGIN,
        {"identifier": "sandro", "password": PASSWORD},
        format="json",
        HTTP_HOST=host,
        HTTP_ORIGIN=origin,
        HTTP_X_FORWARDED_PROTO="https",
        HTTP_X_CSRFTOKEN=token,
    )


def test_x_forwarded_proto_https_hace_la_peticion_segura():
    request = RequestFactory().get("/", HTTP_X_FORWARDED_PROTO="https")
    assert request.is_secure()


def test_sin_x_forwarded_proto_la_peticion_no_es_segura():
    assert not RequestFactory().get("/").is_secure()


@override_settings(CSRF_TRUSTED_ORIGINS=[f"https://{DOMINIO}"])
def test_login_desde_el_dominio_de_confianza_por_https(client, jugador):
    assert login_https(client, f"https://{DOMINIO}").status_code == 200


@override_settings(CSRF_TRUSTED_ORIGINS=[f"https://{DOMINIO}"])
def test_login_desde_un_origen_que_no_esta_en_la_lista(client, jugador):
    assert login_https(client, "https://malo.example.com").status_code == 403


@override_settings(CSRF_TRUSTED_ORIGINS=[], ALLOWED_HOSTS=[DOMINIO])
def test_login_https_al_mismo_host_que_el_origin(client, jugador):
    # nginx reenvía el Host público: con X-Forwarded-Proto: https, el Origin https://<host>
    # es el propio sitio aunque no esté en la lista.
    assert login_https(client, f"https://{DOMINIO}", host=DOMINIO).status_code == 200
