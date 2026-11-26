# Blackjack Trainer: guía para Claude Code

Plataforma educativa de blackjack en español. Monorepo con `backend/` (Django + DRF + SQLite) y `frontend/` (React + TypeScript + Vite + Tailwind v4).

## Convenciones

- Todo el texto visible para el usuario va en español.
- Backend: una app de Django por pilar dentro de `backend/apps/` (`game`, `academy`, `training`, `progress`) más `users`. Cada app expone sus rutas en su propio `urls.py`, montado bajo `/api/<app>/` en `config/urls.py`.
- `AUTH_USER_MODEL = "users.User"`: usa siempre `get_user_model()` o `settings.AUTH_USER_MODEL`, nunca `django.contrib.auth.models.User`.
- Frontend: las llamadas a la API pasan por `src/api/client.ts` y sus tipos están en `src/api/types.ts`. Mantén los tipos alineados con los serializers.
- Estilos: usa los tokens de `src/index.css` (`bg-surface`, `text-muted`, `bg-felt`...) en vez de colores sueltos. Estilo oscuro tipo casino online moderno, acento verde.
- El saldo es siempre virtual: nada de dinero real.
- Diseño: la referencia visual obligatoria está en `docs/maqueta/` (HTML y capturas).
- Base de datos: el modelo está documentado en `docs/db.md`. Las reglas de integridad (rangos, opciones, unicidad) van como `CheckConstraint`/`UniqueConstraint` en los modelos. Tras crear migraciones, regenera `docs/schema.sql` con `python manage.py export_schema` (un test lo comprueba).
- Tests: TDD con pytest + pytest-django en el backend (`apps/<app>/tests/test_*.py`, fixtures comunes en `backend/conftest.py`). Python 3.13 en `backend/.venv` (`pip install -r requirements-dev.txt`).
- Docker: `docker-compose.yml` en la raíz. La BD se configura con `DJANGO_DB_PATH` (en Docker, `/data/db.sqlite3` en el volumen `sqlite_data`) y `backend/docker/entrypoint.sh` migra antes de arrancar. Los tests de integración llevan `@pytest.mark.docker`, se deseleccionan por defecto (`-m "not docker"` en `pytest.ini`) y usan el proyecto `bjt-test` en los puertos 18000/18080.

## Comprobaciones antes de terminar un cambio

- `cd backend && .venv/bin/pytest`
- `cd backend && .venv/bin/pytest -m docker` si tocas Docker, settings, dependencias o el entrypoint
- `cd frontend && npm run build && npm run lint`
