"""Exporta el SQL de creación de tablas de las apps del proyecto a docs/schema.sql.

Concatena la salida de `sqlmigrate` de cada migración, app por app. Hay que volver a
ejecutarlo tras crear migraciones nuevas (un test comprueba que el archivo está al día).
"""

from io import StringIO
from pathlib import Path

from django.conf import settings
from django.core.management import BaseCommand, call_command
from django.db.migrations.loader import MigrationLoader

PROJECT_APPS = ["users", "academy", "game", "training"]
DEFAULT_OUTPUT = Path(settings.BASE_DIR).parent / "docs" / "schema.sql"
HEADER = (
    "-- Esquema SQL de Blackjack Trainer (SQLite), generado con sqlmigrate.\n"
    "-- No editar a mano: python manage.py export_schema"
)


class Command(BaseCommand):
    help = "Exporta el SQL de las migraciones del proyecto a docs/schema.sql"

    def add_arguments(self, parser):
        parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)

    def handle(self, *args, output, **options):
        loader = MigrationLoader(None)
        blocks = []
        for app in PROJECT_APPS:
            names = sorted(name for (label, name) in loader.disk_migrations if label == app)
            for name in names:
                out = StringIO()
                call_command("sqlmigrate", app, name, stdout=out)
                blocks.append(f"-- {app}.{name}\n{out.getvalue().strip()}\n")
        output.write_text(HEADER + "\n\n" + "\n".join(blocks), encoding="utf-8")
        self.stdout.write(self.style.SUCCESS(f"Esquema exportado a {output}"))
