"""Comprobaciones globales del esquema: migraciones al día y docs/schema.sql sincronizado."""

from io import StringIO
from pathlib import Path

import pytest
from django.core.management import call_command
from django.db import connection
from django.db.migrations.loader import MigrationLoader

PROJECT_APPS = ["users", "academy", "game", "training"]
SCHEMA_SQL = Path(__file__).resolve().parents[2] / "docs" / "schema.sql"


def test_no_hay_cambios_de_modelos_sin_migracion(db):
    # makemigrations --check sale con SystemExit(1) si faltan migraciones.
    call_command("makemigrations", "--check", "--dry-run", stdout=StringIO())


def test_todas_las_apps_con_modelos_tienen_migraciones(db):
    loader = MigrationLoader(None)
    for app in PROJECT_APPS:
        assert any(key[0] == app for key in loader.disk_migrations), app


def test_schema_sql_coincide_con_sqlmigrate(transactional_db):
    if connection.vendor != "sqlite":
        pytest.skip("docs/schema.sql está en el dialecto de SQLite")
    # transactional_db: en SQLite, sqlmigrate no puede ejecutarse dentro de una transacción.
    assert SCHEMA_SQL.exists(), "Falta docs/schema.sql: ejecuta manage.py export_schema"
    loader = MigrationLoader(None)
    expected = []
    for app in PROJECT_APPS:
        names = sorted(name for (label, name) in loader.disk_migrations if label == app)
        for name in names:
            out = StringIO()
            call_command("sqlmigrate", app, name, stdout=out)
            expected.append(f"-- {app}.{name}\n{out.getvalue().strip()}\n")
    actual = SCHEMA_SQL.read_text(encoding="utf-8")
    assert actual.split("\n\n", 1)[1] == "\n".join(expected)


@pytest.mark.parametrize("app", PROJECT_APPS)
def test_schema_sql_incluye_todas_las_apps(db, app):
    assert f"-- {app}.0001_initial" in SCHEMA_SQL.read_text(encoding="utf-8")
