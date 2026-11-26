import { vi } from 'vitest'
import { academyFixture, type FakeLesson, type FakeLevel } from './academyData'

/**
 * Backend falso para los tests: sustituye `fetch` e imita las respuestas de la API de Django
 * (sesión, CSRF y errores por campo de DRF). Guarda las peticiones para poder inspeccionarlas.
 */

export interface FakeUser {
  id: number
  username: string
  email: string
  password: string
  experience_level: 'none' | 'basic' | 'counter'
  virtual_balance: string
}

export interface RecordedRequest {
  method: string
  path: string
  body: unknown
  headers: Headers
  credentials: RequestCredentials | undefined
}

const CSRF_TOKEN = 'token-csrf-de-prueba'

const json = (status: number, body?: unknown) =>
  new Response(body === undefined ? null : JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })

const publicUser = ({ password: _password, ...u }: FakeUser) => u

const lessonSummary = ({ slug, title, order, reading_minutes }: FakeLesson) => ({ slug, title, order, reading_minutes })

/** Respuestas de /api/academy/: índice y detalle con anterior/siguiente en orden global. */
function academyResponse(levels: FakeLevel[], path: string): Response | null {
  if (path === '/api/academy/levels/') {
    return json(
      200,
      levels.map(({ lessons, ...lv }) => ({ ...lv, lessons: lessons.map(lessonSummary) })),
    )
  }
  const match = path.match(/^\/api\/academy\/lessons\/([^/]+)\/$/)
  if (!match) return null
  const flat = levels.flatMap((lv) => lv.lessons.map((ls) => ({ ls, lv })))
  const i = flat.findIndex(({ ls }) => ls.slug === match[1])
  if (i === -1) return json(404, { detail: 'No encontrado.' })
  const { ls, lv } = flat[i]
  const link = (x?: { ls: FakeLesson }) => (x ? { slug: x.ls.slug, title: x.ls.title } : null)
  return json(200, {
    ...ls,
    level: { number: lv.number, title: lv.title, slug: lv.slug },
    previous: link(flat[i - 1]),
    next: link(flat[i + 1]),
  })
}

export function createFakeBackend(
  opts: { users?: Partial<FakeUser>[]; loggedInAs?: string; academy?: FakeLevel[]; academyDown?: boolean } = {},
) {
  let nextId = 1
  const users: FakeUser[] = (opts.users ?? []).map((u) => ({
    id: nextId++,
    username: 'sandro',
    email: 'sandro@example.com',
    password: 'una-clave-larga-123',
    experience_level: 'basic',
    virtual_balance: '1000.00',
    ...u,
  }))
  const state = {
    users,
    current: opts.loggedInAs ? (users.find((u) => u.username === opts.loggedInAs) ?? null) : null,
    requests: [] as RecordedRequest[],
    academy: opts.academy ?? academyFixture(),
  }

  const handle = (method: string, path: string, body: Record<string, unknown>, headers: Headers): Response => {
    if (method === 'GET' && path === '/api/health/') {
      return json(200, { status: 'ok', app: 'Blackjack Trainer API', pillars: [] })
    }
    if (method === 'GET' && path === '/api/users/csrf/') {
      document.cookie = `csrftoken=${CSRF_TOKEN}; path=/`
      return json(200, { detail: 'ok' })
    }
    if (method === 'GET' && path.startsWith('/api/academy/')) {
      if (opts.academyDown) return json(500, { detail: 'Error interno del servidor.' })
      const res = academyResponse(state.academy, path)
      if (res) return res
    }
    if (method === 'GET' && path === '/api/users/me/') {
      return state.current ? json(200, publicUser(state.current)) : json(401, { detail: 'No autenticado.' })
    }

    if (method === 'POST' && headers.get('X-CSRFToken') !== CSRF_TOKEN) {
      return json(403, { detail: 'CSRF Failed: CSRF token missing.' })
    }

    if (method === 'POST' && path === '/api/users/login/') {
      const id = String(body.identifier ?? '').toLowerCase()
      const u = state.users.find((x) => x.username.toLowerCase() === id || x.email.toLowerCase() === id)
      if (!u || u.password !== body.password) {
        return json(400, { non_field_errors: ['Usuario o contraseña incorrectos.'] })
      }
      state.current = u
      return json(200, publicUser(u))
    }
    if (method === 'POST' && path === '/api/users/register/') {
      const errors: Record<string, string[]> = {}
      const email = String(body.email ?? '')
      if (state.users.some((x) => x.email.toLowerCase() === email.toLowerCase())) {
        errors.email = ['Ya existe una cuenta con este email.']
      }
      if (state.users.some((x) => x.username === body.username)) {
        errors.username = ['Ya existe un usuario con este nombre.']
      }
      if (String(body.password ?? '').length < 8) {
        errors.password = ['La contraseña es demasiado corta. Debe contener al menos 8 caracteres.']
      }
      if (body.accept_terms !== true) errors.accept_terms = ['Debes aceptar los términos.']
      if (Object.keys(errors).length) return json(400, errors)

      const u: FakeUser = {
        id: nextId++,
        username: String(body.username),
        email,
        password: String(body.password),
        experience_level: (body.experience_level as FakeUser['experience_level']) ?? 'basic',
        virtual_balance: '1000.00',
      }
      state.users.push(u)
      state.current = u
      return json(201, publicUser(u))
    }
    if (method === 'POST' && path === '/api/users/logout/') {
      if (!state.current) return json(401, { detail: 'No autenticado.' })
      state.current = null
      return json(204)
    }
    return json(404, { detail: 'No encontrado.' })
  }

  const fetchMock = vi.fn(async (input: RequestInfo | URL, init: RequestInit = {}) => {
    const url = new URL(String(input), 'http://localhost')
    const method = (init.method ?? 'GET').toUpperCase()
    const headers = new Headers(init.headers)
    const body = init.body ? JSON.parse(String(init.body)) : {}
    state.requests.push({ method, path: url.pathname, body, headers, credentials: init.credentials })
    return handle(method, url.pathname, body, headers)
  })
  vi.stubGlobal('fetch', fetchMock)

  return {
    state,
    /** Peticiones hechas a una ruta concreta (p. ej. '/api/users/login/'). */
    requestsTo: (path: string, method = 'POST') =>
      state.requests.filter((r) => r.path === path && r.method === method),
  }
}
