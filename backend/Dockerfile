# Etapas: runtime (imagen del backend) y test (runtime + pytest).
# docker-compose elige la etapa con `target`.
FROM python:3.13-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# psycopg[binary] trae libpq en la rueda: no hace falta compilar ni instalar librerías del sistema.
COPY requirements.txt requirements-postgres.txt ./
RUN pip install -r requirements-postgres.txt

COPY . .

# Estáticos del admin (los sirve whitenoise). /data queda como punto de montaje opcional
# (SQLite si se arranca sin PostgreSQL), con el usuario sin privilegios como dueño.
# DEBUG=1 solo para este paso: en el build no hay secretos y settings los exige con DEBUG=0.
RUN DJANGO_DEBUG=1 python manage.py collectstatic --noinput \
    && useradd --create-home --uid 1000 app \
    && mkdir -p /data \
    && chown app:app /data
USER app

ENV DJANGO_DB_PATH=/data/db.sqlite3
EXPOSE 8000

HEALTHCHECK --interval=5s --timeout=3s --start-period=20s --retries=5 \
    CMD python docker/healthcheck.py

ENTRYPOINT ["/app/docker/entrypoint.sh"]
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2", "--access-logfile", "-"]

# 3) Tests: la misma imagen con pytest. Ejecuta la suite sin pasar por el entrypoint
# (pytest-django crea su propia BD de tests).
FROM runtime AS test
USER root
RUN pip install -r requirements-dev.txt
USER app
HEALTHCHECK NONE
ENTRYPOINT []
CMD ["pytest", "-p", "no:cacheprovider", "-q"]
