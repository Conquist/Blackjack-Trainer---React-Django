"""La base de datos se elige con variables de entorno: MySQL (Docker) o SQLite (local).

Se importa config.settings en un subproceso limpio para que las variables no se filtren
a la configuración de los propios tests."""

import json
import os
import subprocess
import sys
from pathlib import Path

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


MYSQL_ENV = {
    "DJANGO_DB_ENGINE": "mysql",
    "DJANGO_DB_NAME": "blackjack",
    "DJANGO_DB_USER": "bjt",
    "DJANGO_DB_PASSWORD": "secreto",
    "DJANGO_DB_HOST": "db",
    "DJANGO_DB_PORT": "3306",
}


def test_sin_variables_usa_sqlite_en_el_directorio_del_backend():
    db = load_databases()
    assert db["ENGINE"] == "django.db.backends.sqlite3"
    assert Path(db["NAME"]) == BACKEND_DIR / "db.sqlite3"


def test_sqlite_respeta_la_ruta_de_django_db_path(tmp_path):
    db = load_databases(DJANGO_DB_PATH=str(tmp_path / "otra.sqlite3"))
    assert db["ENGINE"] == "django.db.backends.sqlite3"
    assert db["NAME"] == str(tmp_path / "otra.sqlite3")


def test_mysql_toma_la_conexion_de_las_variables():
    db = load_databases(**MYSQL_ENV)
    assert db["ENGINE"] == "django.db.backends.mysql"
    assert (db["NAME"], db["USER"], db["PASSWORD"], db["HOST"], db["PORT"]) == (
        "blackjack",
        "bjt",
        "secreto",
        "db",
        "3306",
    )


def test_mysql_usa_utf8mb4_tambien_en_la_bd_de_tests():
    db = load_databases(**MYSQL_ENV)
    assert db["OPTIONS"]["charset"] == "utf8mb4"
    assert "STRICT_TRANS_TABLES" in db["OPTIONS"]["init_command"]
    assert db["TEST"]["CHARSET"] == "utf8mb4"
    assert db["TEST"]["COLLATION"].startswith("utf8mb4_")


def test_mysql_puerto_por_defecto():
    env = {k: v for k, v in MYSQL_ENV.items() if k != "DJANGO_DB_PORT"}
    assert load_databases(**env)["PORT"] == "3306"


def test_motor_desconocido_falla_al_arrancar():
    env = {k: v for k, v in os.environ.items() if k not in DB_VARS}
    env["DJANGO_DB_ENGINE"] = "postgres"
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
    for var in ("DJANGO_DB_ENGINE", "DJANGO_DB_NAME", "DJANGO_DB_USER", "DJANGO_DB_PASSWORD", "MYSQL_ROOT_PASSWORD"):
        assert f"{var}=" in example, var
    assert ".env" in (BACKEND_DIR.parent / ".gitignore").read_text(encoding="utf-8").split()
