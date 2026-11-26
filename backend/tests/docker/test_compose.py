"""Integración con Docker: levanta docker-compose.yml real y comprueba healthcheck, frontend,
migraciones al arrancar y persistencia de SQLite en el volumen.

Lentos (build + varios arranques): se ejecutan aparte con `pytest -m docker`.
Usan un proyecto y puertos propios para no tocar el stack de desarrollo."""

import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from apps.academy.content import LEVELS as ACADEMY

pytestmark = pytest.mark.docker

ROOT = Path(__file__).resolve().parents[3]
PROJECT = "bjt-test"
BACKEND_URL = "http://localhost:18000"
FRONTEND_URL = "http://localhost:18080"
ENV = {**os.environ, "BACKEND_PORT": "18000", "FRONTEND_PORT": "18080"}


def compose(*args, check=True, timeout=600):
    result = subprocess.run(
        ["docker", "compose", "-p", PROJECT, "-f", str(ROOT / "docker-compose.yml"), *args],
        cwd=ROOT,
        env=ENV,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if check and result.returncode != 0:
        raise AssertionError(f"docker compose {' '.join(args)} falló:\n{result.stdout}\n{result.stderr}")
    return result


def manage_shell(code):
    return compose("exec", "-T", "backend", "python", "manage.py", "shell", "-c", code).stdout


def get(url):
    with urllib.request.urlopen(url, timeout=5) as resp:
        return resp.status, resp.headers.get("Content-Type", ""), resp.read().decode()


def wait_for_health(url=f"{BACKEND_URL}/api/health/", timeout=90):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if get(url)[0] == 200:
                return
        except (urllib.error.URLError, ConnectionError, OSError):
            pass
        time.sleep(1)
    raise AssertionError(f"{url} no respondió en {timeout}s")


def crear_usuario(username):
    manage_shell(
        "from django.contrib.auth import get_user_model; "
        f"get_user_model().objects.create_user('{username}', '{username}@example.com', 'una-clave-larga-123')"
    )


def usuario_existe(username):
    out = manage_shell(
        "from django.contrib.auth import get_user_model; "
        f"print('existe:', get_user_model().objects.filter(username='{username}').exists())"
    )
    return "existe: True" in out


@pytest.fixture(scope="module", autouse=True)
def stack():
    compose("down", "-v", check=False)
    compose("up", "--build", "-d", "--wait")
    try:
        yield
    finally:
        compose("down", "-v", check=False)


def test_healthcheck_responde_ok():
    status, content_type, body = get(f"{BACKEND_URL}/api/health/")
    assert status == 200
    assert "application/json" in content_type
    assert json.loads(body)["status"] == "ok"


def test_docker_marca_el_backend_como_healthy():
    container = compose("ps", "-q", "backend").stdout.strip()
    result = subprocess.run(
        ["docker", "inspect", "--format", "{{.State.Health.Status}}", container],
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.strip() == "healthy"


@pytest.mark.parametrize("path", ["/", "/entrenar"])
def test_frontend_sirve_la_spa(path):
    status, content_type, body = get(f"{FRONTEND_URL}{path}")
    assert status == 200
    assert "text/html" in content_type
    assert '<div id="root">' in body


def test_frontend_hace_de_proxy_de_la_api():
    status, _, body = get(f"{FRONTEND_URL}/api/health/")
    assert status == 200
    assert json.loads(body)["status"] == "ok"


def test_migraciones_aplicadas_al_arrancar():
    out = compose("exec", "-T", "backend", "python", "manage.py", "showmigrations", "--plan").stdout
    assert "[X]" in out
    assert "[ ]" not in out


def test_datos_persisten_tras_reiniciar_el_contenedor():
    crear_usuario("tras_restart")
    compose("restart", "backend")
    wait_for_health()
    assert usuario_existe("tras_restart")


def test_datos_persisten_tras_recrear_los_contenedores():
    # down sin -v elimina los contenedores pero conserva el volumen con la BD.
    crear_usuario("tras_recrear")
    compose("down")
    compose("up", "-d", "--wait")
    assert usuario_existe("tras_recrear")


def test_la_academia_viene_cargada_al_arrancar():
    status, _, body = get(f"{FRONTEND_URL}/api/academy/levels/")
    assert status == 200
    levels = json.loads(body)
    assert len(levels) == len(ACADEMY)
    assert sum(len(lv["lessons"]) for lv in levels) == sum(len(lv["lessons"]) for lv in ACADEMY)
