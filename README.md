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
- **Base de datos:** SQLite
- **Control de versiones:** Git

## Estructura

```
blackjack-trainer/
├── backend/                  # Django + DRF
│   ├── config/               # settings, urls raíz, /api/health/
│   ├── apps/
│   │   ├── users/            # Usuario personalizado con saldo virtual
│   │   ├── game/             # Jugar: reglas de mesa (/api/game/rules/)
│   │   ├── academy/          # Aprender
│   │   ├── training/         # Entrenar
│   │   └── progress/         # Progresar
│   ├── manage.py
│   └── requirements.txt
└── frontend/                 # React + TS + Vite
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

## Puesta en marcha

Abre dos terminales.

### 1. Backend (puerto 8000)

```bash
cd backend
python -m venv .venv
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

## Endpoints disponibles

| Método | URL | Descripción |
|---|---|---|
| GET | `/api/health/` | Comprueba que la API responde |
| GET | `/api/game/rules/` | Reglas de mesa por defecto |
| GET | `/api/academy/` | Estado del pilar Aprender (provisional) |
| GET | `/api/training/` | Estado del pilar Entrenar (provisional) |
| GET | `/api/progress/` | Estado del pilar Progresar (provisional) |
| — | `/admin/` | Administración de Django |

## Configuración

Los valores por defecto sirven para desarrollo local. Para cambiarlos:

- **Backend:** variables de entorno descritas en `backend/.env.example` (`DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`).
- **Frontend:** copia `frontend/.env.example` a `frontend/.env` y ajusta `VITE_API_URL` (por defecto `http://localhost:8000/api`).

## Comandos útiles

```bash
# Backend
.venv/bin/pytest                 # tests (pytest + pytest-django)
python manage.py export_schema   # regenera docs/schema.sql tras migrar
python manage.py makemigrations  # tras cambiar modelos

# Frontend
npm run build                    # comprobación de tipos + build de producción
npm run lint                     # oxlint
```

## Diseño

Los colores y tipografías salen de la maqueta (HTML y capturas en `docs/maqueta/`) y están definidos como tokens en `frontend/src/index.css` dentro de `@theme`. Tailwind genera utilidades a partir de ellos: `bg-surface`, `text-muted`, `bg-felt`, `text-on-accent`, `font-mono`, etc. Hay además utilidades propias: `panel`, `eyebrow`, `num`, `btn-primary` y `btn-ghost`.
