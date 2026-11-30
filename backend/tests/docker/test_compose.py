"""Integración con Docker: levanta docker-compose.yml real y comprueba healthcheck, frontend,
PostgreSQL (servicio db), migraciones al arrancar, persistencia en el volumen de PostgreSQL y
que la suite completa pasa contra PostgreSQL.

Lentos (build + varios arranques): se ejecutan aparte con `pytest -m docker`.
Usan un proyecto y puertos propios para no tocar el stack de desarrollo."""

import http.cookiejar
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
MAILPIT_URL = "http://localhost:18025"
ENV = {**os.environ, "BACKEND_PORT": "18000", "FRONTEND_PORT": "18080", "MAILPIT_PORT": "18025"}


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


def health_status(service):
    container = compose("ps", "-q", service).stdout.strip()
    result = subprocess.run(
        ["docker", "inspect", "--format", "{{.State.Health.Status}}", container],
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def compose_config():
    return json.loads(compose("config", "--format", "json").stdout)


def test_docker_marca_el_backend_como_healthy():
    assert health_status("backend") == "healthy"


def test_postgres_18_con_healthcheck_y_volumen_persistente():
    db = compose_config()["services"]["db"]
    assert db["image"].startswith("postgres:18")
    assert "healthcheck" in db
    # Desde la imagen 18 los datos van en /var/lib/postgresql/<versión>/docker.
    assert any(v.get("target") == "/var/lib/postgresql" and v.get("type") == "volume" for v in db["volumes"])
    assert health_status("db") == "healthy"


def test_el_backend_espera_a_que_postgres_este_sano():
    depends = compose_config()["services"]["backend"]["depends_on"]
    assert depends["db"]["condition"] == "service_healthy"


def test_el_backend_usa_postgres_con_utf8():
    out = manage_shell(
        "from django.db import connection; "
        "c = connection.cursor(); c.execute('SHOW server_encoding'); "
        "print('motor:', connection.vendor, 'encoding:', c.fetchone()[0], connection.pg_version >= 180000)"
    )
    assert "motor: postgresql encoding: UTF8 True" in out


def test_las_migraciones_en_postgres_coinciden_con_las_del_disco():
    out = manage_shell(
        "from django.db import connection; "
        "from django.db.migrations.loader import MigrationLoader; "
        "c = connection.cursor(); c.execute('SELECT app, name FROM django_migrations'); "
        "aplicadas = set(c.fetchall()); "
        "en_disco = set(MigrationLoader(None, ignore_no_migrations=True).disk_migrations); "
        "print('iguales:', aplicadas == en_disco, len(en_disco))"
    )
    assert "iguales: True" in out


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


def test_la_suite_completa_pasa_contra_postgres():
    # Contenedor de tests (perfil "test") contra el mismo servicio db; Django crea test_<bd>.
    result = compose("--profile", "test", "run", "--rm", "--build", "backend-tests", check=False, timeout=1800)
    assert result.returncode == 0, result.stdout[-5000:] + result.stderr[-3000:]
    assert " passed" in result.stdout
    assert "failed" not in result.stdout.splitlines()[-1]


def test_el_email_de_activacion_llega_a_mailpit():
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    opener.open(f"{FRONTEND_URL}/api/users/csrf/", timeout=5)
    token = next(c.value for c in jar if c.name == "csrftoken")
    payload = {
        "username": "buzon",
        "email": "buzon@example.com",
        "password": "mesa-verde-2026",
        "accept_terms": True,
    }
    req = urllib.request.Request(
        f"{FRONTEND_URL}/api/users/register/",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "X-CSRFToken": token},
        method="POST",
    )
    assert opener.open(req, timeout=10).status == 201

    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        _, _, body = get(f"{MAILPIT_URL}/api/v1/search?query=to:buzon@example.com")
        messages = json.loads(body)["messages"]
        if messages:
            break
        time.sleep(0.5)
    assert messages, "Mailpit no recibió el email de activación"
    assert "Activa tu cuenta" in messages[0]["Subject"]
    _, _, raw = get(f"{MAILPIT_URL}/api/v1/message/{messages[0]['ID']}")
    assert "http://localhost:18080/activar/" in json.loads(raw)["Text"]


def test_la_academia_viene_cargada_al_arrancar():
    status, _, body = get(f"{FRONTEND_URL}/api/academy/levels/")
    assert status == 200
    levels = json.loads(body)
    assert len(levels) == len(ACADEMY)
    assert sum(len(lv["lessons"]) for lv in levels) == sum(len(lv["lessons"]) for lv in ACADEMY)


def login_por_nginx(extra_headers):
    """Login a través del nginx del frontend con un Origin https, como llegaría desde el
    proxy con TLS de producción. Devuelve el código HTTP."""
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    opener.open(f"{FRONTEND_URL}/api/users/csrf/", timeout=5)
    token = next(c.value for c in jar if c.name == "csrftoken")
    req = urllib.request.Request(
        f"{FRONTEND_URL}/api/users/login/",
        data=json.dumps({"identifier": "nadie", "password": "no-importa-123"}).encode(),
        headers={
            "Content-Type": "application/json",
            "X-CSRFToken": token,
            "Origin": "https://localhost:18080",
            **extra_headers,
        },
        method="POST",
    )
    try:
        return opener.open(req, timeout=10).status
    except urllib.error.HTTPError as e:
        return e.code


def test_nginx_reenvia_el_x_forwarded_proto_del_proxy_de_fuera():
    # Con X-Forwarded-Proto: https, Django ve https://localhost:18080 como su propio origen y
    # pasa el CSRF (400: credenciales incorrectas). Si nginx lo pisara con $scheme (http),
    # el Origin no coincidiría y daría 403.
    assert login_por_nginx({"X-Forwarded-Proto": "https"}) == 400


def test_sin_x_forwarded_proto_nginx_usa_el_esquema_de_la_conexion():
    # Sin cabecera, nginx pone $scheme (http): el Origin https no es el del sitio.
    assert login_por_nginx({}) == 403
