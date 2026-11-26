#!/bin/sh
# Arranque del contenedor del backend: aplica las migraciones pendientes sobre la BD
# (DJANGO_DB_PATH, en el volumen persistente) y después ejecuta el comando recibido.
# Si la migración falla, el contenedor no arranca.
set -e

cd "$(dirname "$0")/.."

python manage.py migrate --noinput

exec "$@"
