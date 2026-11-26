#!/bin/sh
# Arranque del contenedor del backend: aplica las migraciones pendientes sobre la BD
# (DJANGO_DB_PATH, en el volumen persistente), carga el contenido de la academia (idempotente)
# y después ejecuta el comando recibido. Si algo falla, el contenedor no arranca.
set -e

cd "$(dirname "$0")/.."

python manage.py migrate --noinput
python manage.py seed_academy

exec "$@"
