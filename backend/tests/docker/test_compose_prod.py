"""docker-compose.prod.yml (override de docker-compose.yml): sin Mailpit, solo nginx publicado
y solo en 127.0.0.1, variables críticas obligatorias, DEBUG=0 y cookies seguras.

La mayoría parsea `docker compose config` (rápido). El último levanta el stack de producción
de verdad en un proyecto y puerto propios. Se usa un --env-file controlado para que el .env
local no cambie el resultado."""

import json
import os
import subprocess
import time
import urllib.request
from pathlib import Path

import pytest

pytestmark = pytest.mark.docker

ROOT = Path(__file__).resolve().parents[3]
DEV = [ROOT / "docker-compose.yml"]
PROD = [ROOT / "docker-compose.yml", ROOT / "docker-compose.prod.yml"]
OBLIGATORIAS = (
    "DJANGO_SECRET_KEY",
    "POSTGRES_PASSWORD",
    "DJANGO_ALLOWED_HOSTS",
    "CSRF_TRUSTED_ORIGINS",
)
VALORES_PROD = {
    "DJANGO_SECRET_KEY": "k3y-de-produccion-" + "x7Qp2LmZ9vR4tW8n" * 3,
    "POSTGRES_PASSWORD": "una-contrasena-de-produccion-segura",
    "DJANGO_ALLOWED_HOSTS": "tudominio.com",
    "CSRF_TRUSTED_ORIGINS": "https://tudominio.com",
}


@pytest.fixture
def env_file(tmp_path):
    path = tmp_path / "vacio.env"
    path.write_text("")
    return path


def compose(files, env_file, *args, project="bjt-prod-config", check=False, timeout=60, **env_vars):
    # Sin las variables del entorno de quien ejecuta los tests que afectan al compose.
    base = {
        k: v
        for k, v in os.environ.items()
        if k not in OBLIGATORIAS and not k.startswith(("DJANGO_", "POSTGRES_", "EMAIL_", "COMPOSE_"))
        and k not in ("BACKEND_PORT", "FRONTEND_PORT", "MAILPIT_PORT", "FRONTEND_URL", "DEFAULT_FROM_EMAIL")
    }
    base.update(env_vars)
    cmd = ["docker", "compose", "-p", project, "--env-file", str(env_file)]
    for f in files:
        cmd += ["-f", str(f)]
    result = subprocess.run([*cmd, *args], cwd=ROOT, env=base, capture_output=True, text=True, timeout=timeout)
    if check and result.returncode != 0:
        raise AssertionError(f"docker compose {' '.join(args)} falló:\n{result.stdout}\n{result.stderr}")
    return result


def config(files, env_file, **env_vars):
    result = compose(files, env_file, "config", "--format", "json", **env_vars)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)["services"]


@pytest.fixture
def prod(env_file):
    return config(PROD, env_file, **VALORES_PROD)


@pytest.fixture
def dev(env_file):
    return config(DEV, env_file)


# --------------------------------------------------------------------- producción


def test_mailpit_no_existe_en_produccion(prod):
    assert "mailpit" not in prod


def test_backend_y_db_no_publican_puertos(prod):
    assert not prod["backend"].get("ports")
    assert not prod["db"].get("ports")


def test_el_backend_no_depende_de_mailpit(prod):
    assert set(prod["backend"]["depends_on"]) == {"db"}
    assert prod["backend"]["depends_on"]["db"]["condition"] == "service_healthy"


def test_el_frontend_publica_solo_en_127_0_0_1_8080(prod):
    ports = prod["frontend"]["ports"]
    assert len(ports) == 1
    assert ports[0]["host_ip"] == "127.0.0.1"
    assert ports[0]["published"] == "8080"
    assert ports[0]["target"] == 80


def test_debug_apagado_y_cookies_seguras_fijos(env_file):
    # Aunque el entorno intente cambiarlos, en producción se quedan fijos.
    env = config(PROD, env_file, **VALORES_PROD, DJANGO_DEBUG="1", DJANGO_SECURE_COOKIES="0")["backend"]["environment"]
    assert env["DJANGO_DEBUG"] == "0"
    assert env["DJANGO_SECURE_COOKIES"] == "1"


def test_las_variables_obligatorias_llegan_a_los_servicios(prod):
    backend = prod["backend"]["environment"]
    assert backend["DJANGO_SECRET_KEY"] == VALORES_PROD["DJANGO_SECRET_KEY"]
    assert backend["DJANGO_ALLOWED_HOSTS"] == VALORES_PROD["DJANGO_ALLOWED_HOSTS"]
    assert backend["CSRF_TRUSTED_ORIGINS"] == VALORES_PROD["CSRF_TRUSTED_ORIGINS"]
    assert backend["DJANGO_DB_PASSWORD"] == VALORES_PROD["POSTGRES_PASSWORD"]
    db = prod["db"]["environment"]
    assert db["POSTGRES_PASSWORD"] == VALORES_PROD["POSTGRES_PASSWORD"]


@pytest.mark.parametrize("variable", OBLIGATORIAS)
@pytest.mark.parametrize("valor", [None, ""], ids=["sin-definir", "vacia"])
def test_config_falla_si_falta_una_variable_obligatoria(env_file, variable, valor):
    valores = {k: v for k, v in VALORES_PROD.items() if k != variable}
    if valor is not None:
        valores[variable] = valor
    result = compose(PROD, env_file, "config", "--format", "json", **valores)
    assert result.returncode != 0
    assert variable in result.stderr


# --------------------------------------------------------------------- desarrollo


def test_el_compose_de_desarrollo_sigue_igual(dev):
    assert set(dev) == {"db", "mailpit", "backend", "frontend"}

    def publicados(servicio):
        return [(p.get("host_ip"), p["published"], p["target"]) for p in dev[servicio].get("ports", [])]

    assert publicados("mailpit") == [(None, "8025", 8025)]
    assert publicados("backend") == [(None, "8000", 8000)]
    assert publicados("frontend") == [(None, "8080", 80)]
    assert publicados("db") == []
    assert set(dev["backend"]["depends_on"]) == {"db", "mailpit"}

    backend = dev["backend"]["environment"]
    # El Docker de desarrollo corre con DEBUG=1: la validación de secretos de settings es
    # solo para producción y aquí se siguen usando los valores por defecto.
    assert backend["DJANGO_DEBUG"] == "1"
    assert backend["DJANGO_SECRET_KEY"] == "cambia-esto-en-produccion"
    assert backend["DJANGO_ALLOWED_HOSTS"] == "localhost,127.0.0.1"
    assert backend["DJANGO_SECURE_COOKIES"] == "0"
    assert backend["DJANGO_DB_PASSWORD"] == "blackjack-dev"
    assert backend["EMAIL_HOST"] == "mailpit"
    assert dev["db"]["environment"]["POSTGRES_PASSWORD"] == "blackjack-dev"
    assert dev["db"]["environment"]["POSTGRES_USER"] == backend["DJANGO_DB_USER"] == "blackjack"
    assert dev["db"]["environment"]["POSTGRES_DB"] == backend["DJANGO_DB_NAME"] == "blackjack"


# --------------------------------------------------------------------- arranque real


def get(url):
    # Host del dominio público, como lo reenvía el proxy; localhost no está en ALLOWED_HOSTS.
    req = urllib.request.Request(url, headers={"Host": "tudominio.com"})
    with urllib.request.urlopen(req, timeout=5) as resp:
        return resp.status, resp.headers, resp.read().decode()


def test_el_stack_de_produccion_arranca_y_solo_expone_nginx(env_file):
    # Puerto propio para no chocar con el stack de desarrollo (8080) ni con bjt-test (18080).
    valores = {**VALORES_PROD, "FRONTEND_PORT": "18090"}
    project = "bjt-prod-test"
    compose(PROD, env_file, "down", "-v", project=project, **valores)
    try:
        compose(PROD, env_file, "up", "--build", "-d", "--wait", project=project, check=True, timeout=900, **valores)

        status, _, body = get("http://127.0.0.1:18090/api/health/")
        assert status == 200 and json.loads(body)["status"] == "ok"

        # Cookies Secure (DJANGO_SECURE_COOKIES=1 fijo en producción).
        _, headers, _ = get("http://127.0.0.1:18090/api/users/csrf/")
        assert "secure" in headers["Set-Cookie"].lower()

        # Ningún puerto del backend ni de la db en el host; mailpit no corre.
        for servicio, puerto in (("backend", "8000"), ("db", "5432")):
            publicado = compose(PROD, env_file, "port", servicio, puerto, project=project, **valores)
            assert publicado.stdout.strip() in ("", ":0"), f"{servicio} publica {publicado.stdout}"
        corriendo = compose(PROD, env_file, "ps", "--services", project=project, **valores).stdout.split()
        assert set(corriendo) == {"db", "backend", "frontend"}
    finally:
        compose(PROD, env_file, "down", "-v", project=project, timeout=300, **valores)
