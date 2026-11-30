"""En producción (DEBUG=False) la app no arranca con secretos inseguros: SECRET_KEY de
desarrollo, corta o de plantilla, ALLOWED_HOSTS vacío o con "*" y contraseña de la BD vacía o
la de desarrollo. En desarrollo (DEBUG=True) todo sigue como antes.

Se importa config.settings en un subproceso limpio con variables de entorno controladas: la
validación se ejecuta de verdad, sin mocks."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
VARS = (
    "DJANGO_DEBUG",
    "DJANGO_SECRET_KEY",
    "DJANGO_ALLOWED_HOSTS",
    "DJANGO_DB_ENGINE",
    "DJANGO_DB_PATH",
    "DJANGO_DB_NAME",
    "DJANGO_DB_USER",
    "DJANGO_DB_PASSWORD",
    "DJANGO_DB_HOST",
    "DJANGO_DB_PORT",
)
CLAVE_VALIDA = "k3y-de-produccion-" + "x7Qp2LmZ9vR4tW8n" * 3  # 66 caracteres
PRODUCCION = {
    "DJANGO_DEBUG": "0",
    "DJANGO_SECRET_KEY": CLAVE_VALIDA,
    "DJANGO_ALLOWED_HOSTS": "tudominio.com",
    "DJANGO_DB_ENGINE": "postgres",
    "DJANGO_DB_PASSWORD": "una-contrasena-de-produccion-segura",
}
# Contraseña por defecto de PostgreSQL en docker-compose.yml (desarrollo).
CONTRASENA_DEV = "blackjack-dev"


def run(**env_vars):
    env = {k: v for k, v in os.environ.items() if k not in VARS}
    env.update({k: v for k, v in env_vars.items() if v is not None})
    code = (
        "import json; from config import settings as s; "
        "print(json.dumps({'debug': s.DEBUG, 'key': s.SECRET_KEY, 'hosts': s.ALLOWED_HOSTS, "
        "'password': s.DATABASES['default'].get('PASSWORD')}))"
    )
    return subprocess.run([sys.executable, "-c", code], cwd=BACKEND_DIR, env=env, capture_output=True, text=True)


def load(**env_vars):
    result = run(**env_vars)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def produccion(**cambios):
    """Variables de producción válidas con algunos cambios (None = sin la variable)."""
    return {**PRODUCCION, **cambios}


def assert_no_arranca(variable, **env_vars):
    result = run(**env_vars)
    assert result.returncode != 0, "los settings se cargaron con un valor inseguro"
    assert "ImproperlyConfigured" in result.stderr
    assert variable in result.stderr


def clave_de_desarrollo():
    return load(DJANGO_DEBUG="1")["key"]


# --------------------------------------------------------------------- caso feliz


def test_produccion_con_valores_validos_arranca():
    conf = load(**produccion())
    assert conf["debug"] is False
    assert conf["key"] == CLAVE_VALIDA
    assert conf["hosts"] == ["tudominio.com"]
    assert conf["password"] == PRODUCCION["DJANGO_DB_PASSWORD"]


def test_produccion_con_sqlite_no_pide_contrasena_de_bd():
    # SQLite no tiene contraseña: la comprobación es solo para PostgreSQL.
    conf = load(**produccion(DJANGO_DB_ENGINE=None, DJANGO_DB_PASSWORD=None))
    assert conf["debug"] is False


def test_clave_de_50_caracteres_vale():
    load(**produccion(DJANGO_SECRET_KEY="a" * 50))


# --------------------------------------------------------------------- SECRET_KEY


def test_sin_secret_key_usa_la_de_desarrollo_y_no_arranca():
    assert_no_arranca("DJANGO_SECRET_KEY", **produccion(DJANGO_SECRET_KEY=None))


def test_secret_key_vacia():
    assert_no_arranca("DJANGO_SECRET_KEY", **produccion(DJANGO_SECRET_KEY=""))


def test_secret_key_de_desarrollo():
    assert_no_arranca("DJANGO_SECRET_KEY", **produccion(DJANGO_SECRET_KEY=clave_de_desarrollo()))


def test_secret_key_de_la_plantilla():
    assert_no_arranca("DJANGO_SECRET_KEY", **produccion(DJANGO_SECRET_KEY="cambia-esto-en-produccion"))


def test_secret_key_de_menos_de_50_caracteres():
    assert_no_arranca("DJANGO_SECRET_KEY", **produccion(DJANGO_SECRET_KEY="a" * 49))


# --------------------------------------------------------------------- ALLOWED_HOSTS


@pytest.mark.parametrize("hosts", ["", " , ", "*", "tudominio.com,*"])
def test_allowed_hosts_vacio_o_con_comodin(hosts):
    assert_no_arranca("DJANGO_ALLOWED_HOSTS", **produccion(DJANGO_ALLOWED_HOSTS=hosts))


def test_allowed_hosts_sin_espacios_ni_entradas_vacias():
    conf = load(**produccion(DJANGO_ALLOWED_HOSTS="tudominio.com, www.tudominio.com,"))
    assert conf["hosts"] == ["tudominio.com", "www.tudominio.com"]


# --------------------------------------------------------------------- contraseña de la BD


def test_contrasena_de_bd_vacia():
    assert_no_arranca("DJANGO_DB_PASSWORD", **produccion(DJANGO_DB_PASSWORD=""))


def test_sin_contrasena_de_bd():
    assert_no_arranca("DJANGO_DB_PASSWORD", **produccion(DJANGO_DB_PASSWORD=None))


def test_contrasena_de_bd_de_desarrollo():
    assert_no_arranca("DJANGO_DB_PASSWORD", **produccion(DJANGO_DB_PASSWORD=CONTRASENA_DEV))


# --------------------------------------------------------------------- desarrollo


def test_en_desarrollo_no_cambia_nada():
    # Los valores inseguros de siempre: con DEBUG=True arranca igual que antes.
    conf = load()
    assert conf["debug"] is True
    assert conf["key"] == clave_de_desarrollo()
    assert conf["hosts"] == ["localhost", "127.0.0.1"]

    conf = load(
        DJANGO_DEBUG="1",
        DJANGO_SECRET_KEY="cambia-esto-en-produccion",
        DJANGO_ALLOWED_HOSTS="*",
        DJANGO_DB_ENGINE="postgres",
        DJANGO_DB_PASSWORD=CONTRASENA_DEV,
    )
    assert conf["key"] == "cambia-esto-en-produccion"
    assert conf["hosts"] == ["*"]
    assert conf["password"] == CONTRASENA_DEV
