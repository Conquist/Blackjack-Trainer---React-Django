# Blackjack Trainer: guía para Claude Code

Plataforma educativa de blackjack en español. Monorepo con `backend/` (Django + DRF + SQLite) y `frontend/` (React + TypeScript + Vite + Tailwind v4).

## Convenciones

- Todo el texto visible para el usuario va en español.
- Backend: una app de Django por pilar dentro de `backend/apps/` (`game`, `academy`, `training`, `progress`) más `users`. Cada app expone sus rutas en su propio `urls.py`, montado bajo `/api/<app>/` en `config/urls.py`.
- `AUTH_USER_MODEL = "users.User"`: usa siempre `get_user_model()` o `settings.AUTH_USER_MODEL`, nunca `django.contrib.auth.models.User`.
- Frontend: las llamadas a la API pasan por `src/api/client.ts` y sus tipos están en `src/api/types.ts`. Mantén los tipos alineados con los serializers.
- Estilos: usa los tokens de `src/index.css` (`bg-surface`, `text-muted`, `bg-felt`...) en vez de colores sueltos. Estilo oscuro tipo casino online moderno, acento verde.
- El saldo es siempre virtual: nada de dinero real.

## Comprobaciones antes de terminar un cambio

- `cd backend && python manage.py test`
- `cd frontend && npm run build && npm run lint`
