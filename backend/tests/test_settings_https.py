"""Despliegue detrás de un proxy con HTTPS: Django se fía de X-Forwarded-Proto y los orígenes
de confianza para CSRF se leen de su propia variable, independiente de CORS.

Se importa config.settings en un subproceso limpio para que las variables no se filtren
a la configuración de los propios tests."""

import json
import os
import subprocess
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
VARS = ("CSRF_TRUSTED_ORIGINS", "CORS_ALLOWED_ORIGINS", "DJANGO_SECURE_COOKIES", "DJANGO_DEBUG")
LOCAL_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]


def load(**env_vars):
    env = {k: v for k, v in os.environ.items() if k not in VARS}
    env.update(env_vars)
    code = (
        "import json; from config import settings as s; "
        "print(json.dumps({'csrf': s.CSRF_TRUSTED_ORIGINS, 'cors': s.CORS_ALLOWED_ORIGINS, "
        "'proxy': list(s.SECURE_PROXY_SSL_HEADER), "
        "'csrf_secure': s.CSRF_COOKIE_SECURE, 'session_secure': s.SESSION_COOKIE_SECURE}))"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], cwd=BACKEND_DIR, env=env, capture_output=True, text=True, check=True
    )
    return json.loads(result.stdout)


def test_se_fia_de_x_forwarded_proto_del_proxy():
    assert load()["proxy"] == ["HTTP_X_FORWARDED_PROTO", "https"]


def test_por_defecto_los_origenes_de_confianza_son_los_locales():
    assert load()["csrf"] == LOCAL_ORIGINS


def test_origenes_de_confianza_desde_su_variable():
    conf = load(CSRF_TRUSTED_ORIGINS="https://tudominio.com, https://www.tudominio.com")
    assert conf["csrf"] == ["https://tudominio.com", "https://www.tudominio.com"]


def test_los_origenes_de_confianza_no_dependen_de_cors():
    conf = load(CORS_ALLOWED_ORIGINS="https://otra-app.com")
    assert conf["cors"] == ["https://otra-app.com"]
    assert conf["csrf"] == LOCAL_ORIGINS

    conf = load(CSRF_TRUSTED_ORIGINS="https://tudominio.com")
    assert conf["csrf"] == ["https://tudominio.com"]
    assert conf["cors"] == LOCAL_ORIGINS


def test_variable_vacia_no_deja_origenes_en_blanco():
    assert load(CSRF_TRUSTED_ORIGINS="")["csrf"] == []


def test_cookies_seguras_desactivadas_por_defecto():
    # En local y en el Docker de desarrollo se entra por http: con cookies "Secure" no habría sesión.
    conf = load()
    assert conf["csrf_secure"] is False
    assert conf["session_secure"] is False


def test_cookies_seguras_con_su_variable():
    conf = load(DJANGO_SECURE_COOKIES="1")
    assert conf["csrf_secure"] is True
    assert conf["session_secure"] is True


def test_check_deploy_sin_avisos_de_csrf():
    env = {k: v for k, v in os.environ.items() if k not in VARS}
    env.update(
        DJANGO_DEBUG="0",
        DJANGO_SECRET_KEY="x" * 60 + "una-clave-de-produccion-larga-y-distinta",
        DJANGO_SECURE_COOKIES="1",
        DJANGO_EMAIL_BACKEND="smtp",
        CSRF_TRUSTED_ORIGINS="https://tudominio.com",
    )
    result = subprocess.run(
        [sys.executable, "manage.py", "check", "--deploy"], cwd=BACKEND_DIR, env=env, capture_output=True, text=True
    )
    salida = result.stdout + result.stderr
    assert "W016" not in salida  # CSRF_COOKIE_SECURE
    assert "W012" not in salida  # SESSION_COOKIE_SECURE
    assert "ERRORS" not in salida
