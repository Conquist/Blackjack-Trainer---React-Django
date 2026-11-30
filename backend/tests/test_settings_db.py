"""La base de datos se elige con variables de entorno: PostgreSQL (Docker) o SQLite (local).

Se importa config.settings en un subproceso limpio para que las variables no se filtren
a la configuración de los propios tests."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
DB_VARS = (
    "DJANGO_DB_ENGINE",
    "DJANGO_DB_PATH",
    "DJANGO_DB_NAME",
    "DJANGO_DB_USER",
    "DJANGO_DB_PASSWORD",
    "DJANGO_DB_HOST",
    "DJANGO_DB_PORT",
)


def load_databases(**env_vars):
    env = {k: v for k, v in os.environ.items() if k not in DB_VARS}
    env.update(env_vars)
    code = (
        "import json; from config import settings; "
        "print(json.dumps(settings.DATABASES['default'], default=str))"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], cwd=BACKEND_DIR, env=env, capture_output=True, text=True, check=True
    )
    return json.loads(result.stdout)


POSTGRES_ENV = {
    "DJANGO_DB_ENGINE": "postgres",
    "DJANGO_DB_NAME": "blackjack",
    "DJANGO_DB_USER": "bjt",
    "DJANGO_DB_PASSWORD": "secreto",
    "DJANGO_DB_HOST": "db",
    "DJANGO_DB_PORT": "5432",
}


def test_sin_variables_usa_sqlite_en_el_directorio_del_backend():
    db = load_databases()
    assert db["ENGINE"] == "django.db.backends.sqlite3"
    assert Path(db["NAME"]) == BACKEND_DIR / "db.sqlite3"


def test_sqlite_respeta_la_ruta_de_django_db_path(tmp_path):
    db = load_databases(DJANGO_DB_PATH=str(tmp_path / "otra.sqlite3"))
    assert db["ENGINE"] == "django.db.backends.sqlite3"
    assert db["NAME"] == str(tmp_path / "otra.sqlite3")


def test_postgres_toma_la_conexion_de_las_variables():
    db = load_databases(**POSTGRES_ENV)
    assert db["ENGINE"] == "django.db.backends.postgresql"
    assert (db["NAME"], db["USER"], db["PASSWORD"], db["HOST"], db["PORT"]) == (
        "blackjack",
        "bjt",
        "secreto",
        "db",
        "5432",
    )


def test_postgres_puerto_por_defecto():
    env = {k: v for k, v in POSTGRES_ENV.items() if k != "DJANGO_DB_PORT"}
    assert load_databases(**env)["PORT"] == "5432"


@pytest.mark.parametrize("motor", ["mysql", "oracle"])
def test_motor_desconocido_falla_al_arrancar(motor):
    # MySQL ya no se admite: la BD de Docker es PostgreSQL.
    env = {k: v for k, v in os.environ.items() if k not in DB_VARS}
    env["DJANGO_DB_ENGINE"] = motor
    result = subprocess.run(
        [sys.executable, "-c", "from config import settings"],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "DJANGO_DB_ENGINE" in result.stderr


def test_env_example_documenta_las_variables_sin_secretos_reales():
    example = (BACKEND_DIR.parent / ".env.example").read_text(encoding="utf-8")
    for var in ("DJANGO_DB_ENGINE", "DJANGO_DB_NAME", "DJANGO_DB_USER", "DJANGO_DB_PASSWORD", "POSTGRES_PASSWORD"):
        assert f"{var}=" in example, var
    assert "MYSQL_" not in example
    assert ".env" in (BACKEND_DIR.parent / ".gitignore").read_text(encoding="utf-8").split()
