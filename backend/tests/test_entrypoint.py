"""El entrypoint del contenedor aplica las migraciones sobre la BD de DJANGO_DB_PATH y luego
ejecuta el comando recibido. Se prueba el script real en un subproceso, sin Docker."""

import os
import sqlite3
import subprocess
import sys
from pathlib import Path

from django.db.migrations.loader import MigrationLoader

from apps.academy.content import LEVELS as ACADEMY

BACKEND_DIR = Path(__file__).resolve().parents[1]
ENTRYPOINT = BACKEND_DIR / "docker" / "entrypoint.sh"


def run_entrypoint(db_path, *command, cwd):
    env = os.environ.copy()
    # Estos tests prueban el script sobre una BD SQLite temporal, también cuando la suite
    # se ejecuta contra PostgreSQL (DJANGO_DB_ENGINE=postgres en el entorno).
    env["DJANGO_DB_ENGINE"] = "sqlite"
    env["DJANGO_DB_PATH"] = str(db_path)
    # El script llama a `python`: que sea el mismo intérprete del venv que ejecuta los tests.
    env["PATH"] = f"{Path(sys.executable).parent}{os.pathsep}{env.get('PATH', '')}"
    return subprocess.run(
        ["sh", str(ENTRYPOINT), *command],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )


def applied_migrations(db_path):
    with sqlite3.connect(db_path) as conn:
        return set(conn.execute("SELECT app, name FROM django_migrations"))


def test_crea_la_bd_y_aplica_todas_las_migraciones(tmp_path):
    db_path = tmp_path / "db.sqlite3"
    result = run_entrypoint(db_path, "true", cwd=tmp_path)

    assert result.returncode == 0, result.stderr
    assert db_path.exists()
    on_disk = set(MigrationLoader(None, ignore_no_migrations=True).disk_migrations)
    assert applied_migrations(db_path) == on_disk


def test_ejecuta_el_comando_recibido_y_propaga_su_codigo_de_salida(tmp_path):
    result = run_entrypoint(tmp_path / "db.sqlite3", "sh", "-c", "echo comando-ejecutado; exit 7", cwd=tmp_path)

    assert "comando-ejecutado" in result.stdout
    assert result.returncode == 7


def test_el_comando_ve_la_bd_ya_migrada(tmp_path):
    db_path = tmp_path / "db.sqlite3"
    script = "from django.contrib.auth import get_user_model; print('usuarios:', get_user_model().objects.count())"
    result = run_entrypoint(db_path, "python", str(BACKEND_DIR / "manage.py"), "shell", "-c", script, cwd=tmp_path)

    assert result.returncode == 0, result.stderr
    assert "usuarios: 0" in result.stdout


def test_dos_arranques_seguidos_conservan_los_datos(tmp_path):
    db_path = tmp_path / "db.sqlite3"
    manage = str(BACKEND_DIR / "manage.py")
    crear = (
        "from django.contrib.auth import get_user_model; "
        "get_user_model().objects.create_user('persistente', 'p@example.com', 'una-clave-larga-123')"
    )
    contar = (
        "from django.contrib.auth import get_user_model; "
        "print('existe:', get_user_model().objects.filter(username='persistente').exists())"
    )

    primero = run_entrypoint(db_path, "python", manage, "shell", "-c", crear, cwd=tmp_path)
    assert primero.returncode == 0, primero.stderr

    segundo = run_entrypoint(db_path, "python", manage, "shell", "-c", contar, cwd=tmp_path)
    assert segundo.returncode == 0, segundo.stderr
    assert "existe: True" in segundo.stdout


def test_si_la_migracion_falla_no_ejecuta_el_comando(tmp_path):
    # SQLite no puede crear el fichero en un directorio que no existe.
    db_path = tmp_path / "no-existe" / "db.sqlite3"
    result = run_entrypoint(db_path, "sh", "-c", "echo comando-ejecutado", cwd=tmp_path)

    assert result.returncode != 0
    assert "unable to open database" in result.stderr  # falla por la BD, no por otra cosa
    assert "comando-ejecutado" not in result.stdout


# Lo que debe quedar en la BD tras arrancar: todo el temario de apps/academy/content.py.
ACADEMIA_COMPLETA = (len(ACADEMY), sum(len(lv["lessons"]) for lv in ACADEMY))


def contar_contenido_academia(db_path):
    with sqlite3.connect(db_path) as conn:
        niveles = conn.execute("SELECT COUNT(*) FROM academy_level").fetchone()[0]
        lecciones = conn.execute("SELECT COUNT(*) FROM academy_lesson").fetchone()[0]
    return niveles, lecciones


def test_carga_el_contenido_de_la_academia(tmp_path):
    db_path = tmp_path / "db.sqlite3"
    result = run_entrypoint(db_path, "true", cwd=tmp_path)

    assert result.returncode == 0, result.stderr
    assert contar_contenido_academia(db_path) == ACADEMIA_COMPLETA


def test_arrancar_dos_veces_no_duplica_la_academia(tmp_path):
    db_path = tmp_path / "db.sqlite3"
    assert run_entrypoint(db_path, "true", cwd=tmp_path).returncode == 0
    segundo = run_entrypoint(db_path, "true", cwd=tmp_path)

    assert segundo.returncode == 0, segundo.stderr
    assert contar_contenido_academia(db_path) == ACADEMIA_COMPLETA
