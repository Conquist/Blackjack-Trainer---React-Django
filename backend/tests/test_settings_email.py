"""El email se configura con variables de entorno: consola por defecto, SMTP (Mailpit en
Docker o un servidor real) con DJANGO_EMAIL_BACKEND=smtp."""

import json
import os
import subprocess
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
EMAIL_VARS = (
    "DJANGO_EMAIL_BACKEND",
    "EMAIL_HOST",
    "EMAIL_PORT",
    "EMAIL_HOST_USER",
    "EMAIL_HOST_PASSWORD",
    "EMAIL_USE_TLS",
    "EMAIL_USE_SSL",
    "DEFAULT_FROM_EMAIL",
    "FRONTEND_URL",
)


def load(**env_vars):
    env = {k: v for k, v in os.environ.items() if k not in EMAIL_VARS}
    env.update(env_vars)
    code = (
        "import json; from config import settings as s; "
        "print(json.dumps({'mailers': s.MAILERS, 'from': s.DEFAULT_FROM_EMAIL, "
        "'frontend': s.FRONTEND_URL, 'activation': s.ACCOUNT_ACTIVATION_MAX_AGE, "
        "'reset': s.PASSWORD_RESET_TIMEOUT}))"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], cwd=BACKEND_DIR, env=env, capture_output=True, text=True, check=True
    )
    return json.loads(result.stdout)


def test_por_defecto_los_emails_salen_por_consola():
    conf = load()
    assert conf["mailers"]["default"]["BACKEND"] == "django.core.mail.backends.console.EmailBackend"
    assert conf["frontend"] == "http://localhost:5173"
    assert conf["from"]


def test_caducidades_de_los_enlaces():
    conf = load()
    assert conf["activation"] == 24 * 60 * 60
    assert conf["reset"] == 60 * 60


def test_smtp_configurable_por_variables():
    conf = load(
        DJANGO_EMAIL_BACKEND="smtp",
        EMAIL_HOST="smtp.example.com",
        EMAIL_PORT="587",
        EMAIL_HOST_USER="avisos",
        EMAIL_HOST_PASSWORD="secreto",
        EMAIL_USE_TLS="1",
        DEFAULT_FROM_EMAIL="Blackjack Trainer <avisos@example.com>",
        FRONTEND_URL="https://bjt.example/",
    )
    mailer = conf["mailers"]["default"]
    assert mailer["BACKEND"] == "django.core.mail.backends.smtp.EmailBackend"
    assert mailer["OPTIONS"] == {
        "host": "smtp.example.com",
        "port": 587,
        "username": "avisos",
        "password": "secreto",
        "use_tls": True,
        "use_ssl": False,
    }
    assert conf["from"] == "Blackjack Trainer <avisos@example.com>"
    assert conf["frontend"] == "https://bjt.example"  # sin la barra final


def test_smtp_sin_credenciales_como_mailpit():
    mailer = load(DJANGO_EMAIL_BACKEND="smtp", EMAIL_HOST="mailpit", EMAIL_PORT="1025")["mailers"]["default"]
    assert mailer["OPTIONS"]["host"] == "mailpit"
    assert mailer["OPTIONS"]["port"] == 1025
    assert mailer["OPTIONS"]["use_tls"] is False


def test_backend_de_email_desconocido_falla_al_arrancar():
    env = {k: v for k, v in os.environ.items() if k not in EMAIL_VARS}
    env["DJANGO_EMAIL_BACKEND"] = "palomas"
    result = subprocess.run(
        [sys.executable, "-c", "from config import settings"], cwd=BACKEND_DIR, env=env, capture_output=True, text=True
    )
    assert result.returncode != 0
    assert "DJANGO_EMAIL_BACKEND" in result.stderr
