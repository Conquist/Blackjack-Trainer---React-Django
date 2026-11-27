# Blackjack Trainer: guía para Claude Code

Plataforma educativa de blackjack en español. Monorepo con `backend/` (Django + DRF + SQLite) y `frontend/` (React + TypeScript + Vite + Tailwind v4).

## Convenciones

- Todo el texto visible para el usuario va en español.
- Backend: una app de Django por pilar dentro de `backend/apps/` (`game`, `academy`, `training`, `progress`) más `users`. Cada app expone sus rutas en su propio `urls.py`, montado bajo `/api/<app>/` en `config/urls.py`.
- `AUTH_USER_MODEL = "users.User"`: usa siempre `get_user_model()` o `settings.AUTH_USER_MODEL`, nunca `django.contrib.auth.models.User`.
- Frontend: las llamadas a la API pasan por `src/api/client.ts` y sus tipos están en `src/api/types.ts`. Mantén los tipos alineados con los serializers. La API va al mismo origen (`/api`: proxy de Vite en desarrollo, nginx en Docker).
- Autenticación: sesión de Django (cookie `HttpOnly` + CSRF), sin JWT. La API responde 401 sin sesión (`apps.users.authentication.SessionAuthentication401`) y se entra con usuario o email (`apps.users.backends`). Los endpoints que necesiten usuario llevan `permission_classes = [IsAuthenticated]`; por defecto siguen `AllowAny`. En el frontend, `useAuth()` da el usuario y `RequireAuth`/`GuestOnly` protegen las rutas (`src/AppRoutes.tsx`).
- Estilos: usa los tokens de `src/index.css` (`bg-surface`, `text-muted`, `bg-felt`...) en vez de colores sueltos. Estilo oscuro tipo casino online moderno, acento verde.
- El saldo es siempre virtual: nada de dinero real.
- Diseño: la referencia visual obligatoria está en `docs/maqueta/` (HTML y capturas).
- Academia: el contenido está en `backend/apps/academy/content.py` y se carga con `python manage.py seed_academy` (idempotente, retira lo que ya no está; el entrypoint de Docker lo ejecuta tras migrar). La estrategia básica de la academia es para 6 barajas, S17, 3:2, DAS y rendición temprana (tabla de Wizard of Odds de 4-8 barajas), como las reglas por defecto de la mesa (`apps/game/rules.py`); `test_engine_strategy.py` comprueba que la tabla coincide con el motor. Si cambian esas reglas, hay que revisar la tabla. Las claves de `illustration` deben existir en `frontend/src/components/academy/illustrations.tsx`; la lista está fijada en los tests de ambos lados. La API de la academia es pública (`AllowAny`).
- Jugar: el motor está en `backend/apps/game/engine/` y es Python puro (un test comprueba que no importa Django). Las cartas son códigos de valor + palo (`"AS"`, `"10H"`; palos S/H/D/C). `apps/game/services.py` une el motor con la BD: `Round.engine_state` guarda el estado entre peticiones y cada apuesta o pago crea su `BalanceTransaction` en una transacción. La API nunca devuelve el zapato ni la carta oculta antes de liquidar. En los tests, los zapatos predefinidos se colocan en `GameSession.shoe`. La rendición por defecto es temprana: con un 10 o un As de la banca puedes rendirte antes de que mire la carta oculta.
- Ayudas de la mesa: `engine/strategy.py` da la jugada correcta según las reglas (tablas de Wizard of Odds para 1 baraja, 2 barajas y 3-8 barajas, S17/H17, DAS, rendición temprana o tardía según si la banca ya ha mirado). Sus tests comparan cada casilla con las tablas copiadas en `test_engine_strategy.py`. Cada jugada de la mano se guarda como `Decision` y la respuesta lleva `decision` (el seguro se corrige pero no se guarda). `engine/count.py` calcula el Hi-Lo de las cartas vistas: un zapato completo suma 0, así que es lo contrario de lo que queda en el zapato más la carta oculta; la API lo devuelve como `count` en la ronda y en la partida.
- Base de datos: el modelo está documentado en `docs/db.md`. Las reglas de integridad (rangos, opciones, unicidad) van como `CheckConstraint`/`UniqueConstraint` en los modelos. Tras crear migraciones, regenera `docs/schema.sql` con `python manage.py export_schema` (un test lo comprueba).
- Tests: TDD con pytest + pytest-django en el backend (`apps/<app>/tests/test_*.py`, fixtures comunes en `backend/conftest.py`). En el frontend, Vitest + Testing Library (`src/**/*.test.tsx`), con `src/test/fakeBackend.ts` para simular la API y `src/test/renderApp.tsx` para montar la app. Python 3.13 en `backend/.venv` (`pip install -r requirements-dev.txt`).
- Docker: `docker-compose.yml` en la raíz. La BD se configura con `DJANGO_DB_PATH` (en Docker, `/data/db.sqlite3` en el volumen `sqlite_data`) y `backend/docker/entrypoint.sh` migra antes de arrancar. Los tests de integración llevan `@pytest.mark.docker`, se deseleccionan por defecto (`-m "not docker"` en `pytest.ini`) y usan el proyecto `bjt-test` en los puertos 18000/18080.

## Comprobaciones antes de terminar un cambio

- `cd backend && .venv/bin/pytest`
- `cd backend && .venv/bin/pytest -m docker` si tocas Docker, settings, dependencias o el entrypoint
- `cd frontend && npm test && npm run build && npm run lint`
