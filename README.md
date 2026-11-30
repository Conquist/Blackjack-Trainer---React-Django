# Blackjack Trainer

Plataforma web educativa para aprender blackjack: jugar contra la banca, entender la estrategia matemática y aprender a contar cartas.

| Pilar | Qué ofrece | App de Django | Ruta del frontend |
|---|---|---|---|
| Jugar | Blackjack contra la banca, reglas configurables, saldo virtual | `apps/game` | `/jugar` |
| Aprender | Academia por niveles, de las reglas al conteo | `apps/academy` | `/aprender` |
| Entrenar | Hi-Lo, Running Count, True Count, velocidad, simulaciones | `apps/training` | `/entrenar` |
| Progresar | Estadísticas, errores y evolución | `apps/progress` | `/progresar` |

Los usuarios (con su saldo virtual) viven en `apps/users`.

## Stack

- **Frontend:** React 19 + TypeScript + Vite + Tailwind CSS v4 + React Router
- **Backend:** Django 6 + Django REST Framework + django-cors-headers
- **Base de datos:** PostgreSQL 18 en Docker (driver `psycopg` 3, UTF-8); SQLite en el desarrollo local sin Docker
- **Contenedores:** Docker + Docker Compose (gunicorn + whitenoise en el backend, nginx en el frontend)
- **Control de versiones:** Git

## Estructura

```
blackjack-trainer/
├── docker-compose.yml        # Servicios db (PostgreSQL), backend y frontend + volumen de PostgreSQL
├── .env.example              # Variables de docker-compose (copiar a .env)
├── docs/
│   ├── maqueta/              # Referencia visual obligatoria (HTML y capturas)
│   ├── db.md                 # Modelo de datos: diagrama ER y decisiones
│   └── schema.sql            # SQL de creación de tablas (generado)
├── backend/                  # Django + DRF
│   ├── config/               # settings, urls raíz, /api/health/
│   ├── apps/
│   │   ├── users/            # Usuario con saldo virtual y movimientos de saldo
│   │   ├── game/             # Jugar: partidas, rondas, manos y decisiones
│   │   ├── academy/          # Aprender: niveles y lecciones
│   │   ├── training/         # Entrenar: sesiones e intentos
│   │   └── progress/         # Progresar (sin modelos: calcula estadísticas)
│   │   # cada app: models.py, migrations/, admin.py y tests/
│   ├── tests/                # Tests globales (migraciones, schema.sql, entrypoint)
│   │   └── docker/           # Integración con Docker (pytest -m docker)
│   ├── docker/entrypoint.sh  # Aplica migraciones y arranca el servidor
│   ├── Dockerfile
│   ├── conftest.py           # Fixtures comunes de pytest
│   ├── manage.py
│   ├── requirements.txt
│   └── requirements-dev.txt  # + pytest y pytest-django
└── frontend/                 # React + TS + Vite
    ├── Dockerfile            # Build de Vite + nginx
    ├── nginx.conf            # SPA + proxy de /api, /admin y /static al backend
    └── src/
        ├── api/              # Cliente HTTP y tipos de la API
        ├── components/
        │   └── layout/       # Sidebar, Topbar, AppLayout
        ├── hooks/            # useApi
        ├── pages/            # Una página por pilar
        └── index.css         # Tailwind + tokens de diseño de la maqueta
```

## Requisitos

- Python 3.13 (Django 6.1 requiere 3.12 o superior)
- Node.js 20.19 o superior (recomendado 22)

## Puesta en marcha con Docker

Solo necesitas Docker Desktop (o Docker Engine con Compose v2). Desde la raíz del repo:

```bash
cp .env.example .env             # opcional en desarrollo: cambia las contraseñas
docker compose up --build -d     # construye y arranca PostgreSQL, backend y frontend
```

- App: http://localhost:8080
- API: http://localhost:8000/api/health/ (también a través del frontend: http://localhost:8080/api/health/)
- Admin: http://localhost:8080/admin/

Cómo funciona:

- **PostgreSQL 18:** el servicio `db` (`postgres:18`, UTF-8) guarda los datos en el volumen `postgres_data` (montado en `/var/lib/postgresql`, como pide la imagen 18). Tiene healthcheck (`pg_isready`) y el backend no arranca hasta que la BD está `healthy`. Las credenciales salen de `.env` (`POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`); sin `.env` se usan valores de desarrollo. El usuario de la app es el dueño de la BD y puede crear la de tests. El puerto 5432 no se publica: para entrar, `docker compose exec db psql -U blackjack blackjack`.
- **Migraciones al arrancar:** el entrypoint del backend ejecuta `migrate` antes de lanzar gunicorn. Si la migración falla, el contenedor no arranca.
- **Datos persistentes:** sobreviven a `restart`, a `down` y a reconstruir las imágenes. Solo `docker compose down -v` borra el volumen.
- **Healthcheck:** Docker llama a `/api/health/` cada 5 s y el frontend no arranca hasta que el backend está `healthy` (lo ves con `docker compose ps`).
- **Mismo origen:** nginx sirve la SPA y hace de proxy de `/api/`, `/admin/` y `/static/` hacia el backend, así que no hace falta CORS.

```bash
docker compose ps                                       # estado y healthcheck
docker compose logs -f backend                          # logs de gunicorn
docker compose exec backend python manage.py createsuperuser
docker compose down                                     # para (conserva los datos)
docker compose down -v                                  # para y borra la BD
docker compose --profile test run --rm --build backend-tests   # suite del backend contra PostgreSQL
```

Si los puertos 8000 u 8080 están ocupados: `BACKEND_PORT=9000 FRONTEND_PORT=9080 docker compose up -d`. Este compose es para desarrollo (DEBUG=1, Mailpit, todos los puertos publicados). Para un servidor, mira [Despliegue en producción](#despliegue-en-producción).

### Correo: activación de cuenta y recuperación de contraseña

Al registrarse, la cuenta queda inactiva hasta abrir el enlace del email (caduca en 24 h). «¿Olvidaste tu contraseña?» envía un enlace de un solo uso que caduca en 1 h.

- **En Docker** los emails van a **Mailpit**, que los guarda sin enviarlos fuera: ábrelos en http://localhost:8025 (`MAILPIT_PORT`).
- **Sin Docker** (`runserver`) se imprimen en la terminal del backend. Los enlaces apuntan a `FRONTEND_URL` (por defecto http://localhost:5173).
- **SMTP real:** en `.env`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS=1`, `DEFAULT_FROM_EMAIL` y la `FRONTEND_URL` pública. Sin Docker, además `DJANGO_EMAIL_BACKEND=smtp`.

Las cuentas creadas antes de este cambio siguen activas. Para activar una a mano: `docker compose exec backend python manage.py shell -c "from apps.users.models import User; User.objects.filter(username='NOMBRE').update(is_active=True)"`.

### Migrar los datos de MySQL a PostgreSQL

Hasta esta versión la BD de Docker era MySQL, en el volumen `<proyecto>_mysql_data` (p. ej. `blackjack-trainer_mysql_data`). Los datos se pasan a PostgreSQL con `dumpdata`/`loaddata` de Django:

```bash
# 1. Exportar con el stack antiguo (MySQL) todavía en marcha, ANTES de reconstruir con este código.
#    Si ya has actualizado el código, levanta el antiguo desde el último commit con MySQL:
#      git worktree add ../bjt-mysql 033297f && cp .env ../bjt-mysql/ && (cd ../bjt-mysql && docker compose -p blackjack-trainer up -d)
#    y ejecuta los pasos 1 y 2 desde ../bjt-mysql.
docker compose exec backend python manage.py dumpdata \
  --natural-foreign --natural-primary \
  -e contenttypes -e auth.permission -e admin.logentry -e sessions -e academy \
  --indent 2 -o /tmp/datos.json
docker compose cp backend:/tmp/datos.json datos.json

# 2. Parar el stack antiguo (sin -v: el volumen de MySQL se queda como copia de seguridad)
docker compose down

# 3. Arrancar PostgreSQL y el backend (el entrypoint crea las tablas y carga la academia)
docker compose up --build -d

# 4. Cargar los datos en PostgreSQL
docker compose cp datos.json backend:/tmp/datos.json
docker compose exec backend python manage.py loaddata /tmp/datos.json
```

La academia se queda fuera del volcado (`-e academy`): el entrypoint ya la carga con `seed_academy` y ningún otro dato apunta a ella. `loaddata` ajusta las secuencias de PostgreSQL, así que los ids nuevos siguen tras los importados. Comprueba el resultado con `docker compose exec backend python manage.py shell -c "from apps.users.models import User; print(User.objects.count())"` y borra `datos.json` cuando acabes (lleva los hashes de las contraseñas). Cuando todo esté bien, el volumen viejo se elimina con `docker volume rm blackjack-trainer_mysql_data` (y `git worktree remove ../bjt-mysql` si lo usaste). Si vienes de la versión con SQLite, exporta igual desde `backend/db.sqlite3` (`DJANGO_DB_ENGINE=sqlite .venv/bin/python manage.py dumpdata ...` con las mismas opciones) y sigue desde el paso 3.

## Despliegue en producción

En producción se usa `docker-compose.yml` con el override `docker-compose.prod.yml`. Respecto al de desarrollo cambia esto:

- **Sin Mailpit.** El correo sale por un SMTP real y el backend no depende de Mailpit.
- **Solo se publica nginx, y solo en `127.0.0.1:8080`.** El backend y PostgreSQL no publican ningún puerto: solo se llega a ellos por la red interna de Docker. Delante tiene que ir un proxy con TLS (Caddy, nginx del servidor, Traefik...) que reenvíe a `127.0.0.1:8080` y mande `X-Forwarded-Proto: https`.
- **DEBUG=0 y cookies `Secure`, fijos.**
- **Variables obligatorias.** Si falta alguna o está vacía, `docker compose` no arranca y dice cuál es.
- **Secretos comprobados.** Con DEBUG=0, Django no arranca si la `DJANGO_SECRET_KEY` está vacía, es la de desarrollo o la de la plantilla (`cambia-esto-en-produccion`) o tiene menos de 50 caracteres. Tampoco si `DJANGO_ALLOWED_HOSTS` está vacío o lleva `*`, ni si la contraseña de PostgreSQL está vacía o es la de desarrollo (`blackjack-dev`).

### 1. Generar la SECRET_KEY

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(64))"
```

Da 86 caracteres sin `$`. No uses claves con `$`, porque docker compose lo interpreta como una variable dentro de `.env`. Genera también así la contraseña de PostgreSQL.

### 2. Rellenar el `.env`

Copia `.env.example` a `.env` en el servidor (no se sube al repo) y rellena:

| Variable | Valor |
| --- | --- |
| `DJANGO_SECRET_KEY` | La clave generada en el paso 1 (obligatoria) |
| `DJANGO_ALLOWED_HOSTS` | El dominio público, p. ej. `tudominio.com` (obligatoria) |
| `CSRF_TRUSTED_ORIGINS` | El origen público con https, p. ej. `https://tudominio.com` (obligatoria) |
| `POSTGRES_PASSWORD` | Contraseña de PostgreSQL de la app (obligatoria) |
| `FRONTEND_URL` | `https://tudominio.com`: los enlaces de los emails de activación y recuperación |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL` | El SMTP real. Sin él, los emails de activación no salen |

`POSTGRES_PASSWORD` solo se aplica la primera vez que PostgreSQL crea el volumen `postgres_data`. Si después la cambias en `.env`, cámbiala también dentro de la BD (`ALTER USER blackjack PASSWORD '...'` con `docker compose exec db psql -U blackjack blackjack`).

### 3. Arrancar

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

Para comprobar la configuración sin arrancar nada: `docker compose -f docker-compose.yml -f docker-compose.prod.yml config`. Los demás comandos (`ps`, `logs`, `exec`, `down`) llevan los mismos dos `-f`.

## Puesta en marcha sin Docker (desarrollo)

Abre dos terminales.

### 1. Backend (puerto 8000)

La primera vez, crea el entorno virtual con Python 3.13. Si usas conda, ejecuta antes `conda deactivate` (hasta que desaparezca `(base)` del prompt): con conda activo, `python` es el de conda y el venv queda mezclado, lo que provoca errores como `segmentation fault`.

```bash
cd backend
python3.13 -m venv .venv         # solo la primera vez; si .venv ya existe, sáltalo
source .venv/bin/activate        # En Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py createsuperuser # opcional, para entrar en /admin/
python manage.py runserver
```

### 2. Frontend (puerto 5173)

```bash
cd frontend
npm install
npm run dev
```

Abre http://localhost:5173. En la página de inicio verás **«Conectado a Blackjack Trainer API»** si los dos servidores se comunican bien, y en **Jugar** las reglas de mesa que devuelve Django.

## Base de datos

El diagrama completo y el porqué de cada decisión están en [docs/db.md](docs/db.md). En resumen:

| App | Tablas | Para qué sirven |
|---|---|---|
| `users` | `User`, `BalanceTransaction` | El usuario con su saldo virtual (empieza con 1.000 fichas y nunca baja de 0), su nivel de experiencia y el historial de movimientos del saldo (apuestas, pagos, recargas). |
| `academy` | `Level`, `Lesson` | Los 7 niveles y sus 29 lecciones, ordenadas. El texto se guarda como lista de bloques (párrafos y listas) y la ilustración como una clave que pinta el frontend. |
| `game` | `GameSession` → `Round` → `Hand` → `Decision` | Una partida guarda las reglas con las que se jugó (barajas, S17/H17, 3:2 o 6:5, rendición, seguro...). Cada ronda tiene una o varias manos (más de una si divides) y cada mano guarda las decisiones del jugador junto a la jugada correcta. |
| `training` | `TrainingSession` → `TrainingAttempt` | Cada ejercicio (Running Count, True Count o Estrategia básica) y cada intento, con su acierto y su tiempo de respuesta. |
| `progress` | (ninguna) | Las estadísticas se calcularán a partir de `Decision` y `TrainingAttempt`, sin duplicar datos. |

Las reglas de integridad no dependen de los formularios: son restricciones `CHECK` y `UNIQUE` en la propia base de datos. Por ejemplo, rechaza un saldo negativo, un email repetido (sin distinguir mayúsculas), 9 barajas, una carta de la banca fuera de 2–11 o una decisión marcada como acierto cuando la acción no coincide con la correcta.

### Cómo ver el resultado

Desde `backend/` y con el venv activado (`source .venv/bin/activate`):

1. **Ejecutar los tests**, que documentan cada regla con un nombre en español (`test_saldo_negativo_no_se_puede_guardar`...):
   ```bash
   pytest -v                         # todos
   pytest apps/game -v               # solo una app
   ```
2. **Crear las tablas en tu base de datos local** (`db.sqlite3`) y verlas en el admin:
   ```bash
   python manage.py migrate
   python manage.py seed_academy     # carga las 29 lecciones de la academia
   python manage.py createsuperuser
   python manage.py runserver        # http://localhost:8000/admin/
   ```
   En el admin aparecen usuarios, movimientos de saldo, niveles y lecciones, partidas, rondas, manos, decisiones, sesiones de entrenamiento e intentos.
3. **Probar las restricciones a mano** con `python manage.py shell`:
   ```python
   from apps.users.models import User
   u = User.objects.create_user("prueba", "prueba@example.com", "una-clave-larga")
   u.virtual_balance            # Decimal('1000.00')
   u.virtual_balance = -5
   u.save()                     # IntegrityError: CHECK constraint failed
   ```
4. **Ver el SQL de las tablas** en [docs/schema.sql](docs/schema.sql), o abrir `db.sqlite3` con cualquier visor de SQLite (por ejemplo `sqlite3 db.sqlite3 ".tables"`).

Si cambias un modelo: `python manage.py makemigrations`, `python manage.py migrate` y `python manage.py export_schema` (un test falla si `docs/schema.sql` se queda desactualizado).

## Endpoints disponibles

| Método | URL | Descripción |
|---|---|---|
| GET | `/api/health/` | Comprueba que la API responde |
| GET | `/api/users/csrf/` | Entrega la cookie `csrftoken` |
| POST | `/api/users/register/` | Registro (usuario, email, contraseña, nivel, `accept_terms`): crea la cuenta inactiva y envía el email de activación; no inicia sesión |
| POST | `/api/users/activate/` | Activa la cuenta con el token del enlace (`{token}`); 400 con `code` `invalid`, `expired` (más de 24 h) o `used` |
| POST | `/api/users/activation/resend/` | Reenvía el email de activación (`{email}`); responde igual exista o no la cuenta |
| POST | `/api/users/password/forgot/` | Envía el enlace para restablecer la contraseña (`{email}`); responde igual exista o no la cuenta |
| POST | `/api/users/password/reset/` | Fija la contraseña nueva (`{uid, token, password}`); enlace de un solo uso que caduca en 1 h |
| POST | `/api/users/login/` | Login con usuario o email; `remember: false` caduca al cerrar el navegador. Una cuenta sin activar da 400 con `code: "inactive"` |
| POST | `/api/users/logout/` | Cierra la sesión (requiere sesión) |
| GET | `/api/users/me/` | Usuario actual y saldo (401 sin sesión) |
| GET | `/api/game/rules/` | Reglas de mesa por defecto |
| GET | `/api/academy/` | Estado del pilar Aprender |
| GET | `/api/academy/levels/` | Índice de la academia: niveles en orden con el resumen de sus lecciones (público) |
| GET | `/api/academy/lessons/<slug>/` | Lección completa: párrafos, ilustración, test opcional, nivel y lecciones anterior y siguiente (público) |
| GET | `/api/training/` | Estado del pilar Entrenar (provisional) |
| GET | `/api/progress/` | Estado del pilar Progresar (provisional) |
| — | `/admin/` | Administración de Django |

## Configuración

Los valores por defecto sirven para desarrollo local. Para cambiarlos:

- **Docker:** variables de `.env` en la raíz (plantilla en `.env.example`): contraseña de PostgreSQL, puertos y SMTP.
- **Backend sin Docker:** variables de entorno descritas en `backend/.env.example` (`DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `DJANGO_DB_ENGINE` y `DJANGO_DB_*`, `DJANGO_EMAIL_BACKEND` y `EMAIL_*`, `FRONTEND_URL`).
- **Frontend:** por defecto llama a `/api` en el mismo origen (el proxy de Vite lo lleva a `http://localhost:8000`), así la cookie de sesión y el CSRF funcionan igual que en Docker. Solo si necesitas otra URL, copia `frontend/.env.example` a `frontend/.env` y ajusta `VITE_API_URL`.

## Comandos útiles

```bash
# Backend
.venv/bin/pytest                 # tests (pytest + pytest-django), sin los de Docker
.venv/bin/pytest -m docker       # integración con Docker (~3 min: build, PostgreSQL, Mailpit, persistencia y la suite contra PostgreSQL)
python manage.py export_schema   # regenera docs/schema.sql tras migrar
python manage.py seed_academy    # carga o actualiza la academia y retira lo que ya no está (Docker lo hace al arrancar)
python manage.py makemigrations  # tras cambiar modelos

# Frontend
npm test                         # tests (Vitest + Testing Library)
npm run build                    # comprobación de tipos + build de producción
npm run lint                     # oxlint
```

## Diseño

Los colores y tipografías salen de la maqueta (HTML y capturas en `docs/maqueta/`) y están definidos como tokens en `frontend/src/index.css` dentro de `@theme`. Tailwind genera utilidades a partir de ellos: `bg-surface`, `text-muted`, `bg-felt`, `text-on-accent`, `font-mono`, etc. Hay además utilidades propias: `panel`, `eyebrow`, `num`, `btn-primary` y `btn-ghost`.
