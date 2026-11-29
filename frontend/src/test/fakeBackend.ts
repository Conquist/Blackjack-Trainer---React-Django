import { vi } from 'vitest'
import type { BalanceSeries, HiLoCount, RoundState, TableRules, TrainingProgress } from '../api/types'
import { academyFixture, type FakeLesson, type FakeLevel } from './academyData'
import { defaultRules, freshCount } from './gameData'
import { emptyBalance, emptyProgress } from './progressData'

/** Respuesta guionizada de la mesa: el estado de la ronda o un error de la API. */
export type FakeReply = RoundState | { status: number; body: unknown }

/**
 * Mesa falsa. No reimplementa el motor: cada test dice qué devuelve el backend al repartir
 * (`deal`) y a cada acción (`act`).
 */
export interface FakeGame {
  rules?: Partial<TableRules>
  /** Ronda en juego al entrar en la mesa. */
  round?: RoundState | null
  /** Conteo Hi-Lo de la partida al entrar en la mesa. */
  count?: HiLoCount
  deal?: (bet: number) => FakeReply
  act?: (action: string, round: RoundState) => FakeReply
}

/** Intento de entrenamiento tal como lo envía el navegador. */
export interface FakeAttemptBody {
  prompt: unknown
  answer: string
  response_ms: number
}

/** Corrección guionizada de un intento: la respuesta correcta y el acierto, o un error de la API. */
export type FakeGrade = { expected_answer: string; is_correct: boolean } | { status: number; body: unknown }

/**
 * Entrenamiento falso. No corrige nada: cada test dice qué devuelve el backend a cada intento
 * (`grade`). Las sesiones sí se crean y se cierran como en el de verdad.
 */
export interface FakeTraining {
  grade?: (body: FakeAttemptBody, mode: string) => FakeGrade
}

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
  /** Cuenta activada por email (por defecto, sí). */
  is_active: boolean
}

/**
 * Email enviado por el backend falso. Los enlaces usan tokens legibles: `/activar/act-<id>` y
 * `/restablecer/u<id>/reset-<id>`. Un token de activación que empiece por `caducado` da «caducado».
 */
export interface FakeEmail {
  to: string
  kind: 'activation' | 'reset'
  link: string
}

export const ACTIVATION_SENT = 'Si hay una cuenta pendiente de activar con ese email, te hemos enviado un enlace nuevo.'
export const RESET_SENT = 'Si el email corresponde a una cuenta, te hemos enviado un enlace para restablecer la contraseña.'
const INACTIVE_LOGIN = 'Tu cuenta aún no está activada. Revisa tu correo y abre el enlace de activación.'
const INVALID_EMAIL = ['Introduzca una dirección de correo electrónico válida.']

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

const publicUser = ({ password: _password, is_active: _active, ...u }: FakeUser) => u
const validEmail = (email: string) => /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)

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
  opts: {
    users?: Partial<FakeUser>[]
    loggedInAs?: string
    academy?: FakeLevel[]
    academyDown?: boolean
    game?: FakeGame
    training?: FakeTraining
    /** Estadísticas de /api/progress/training/ o un error de la API. Por defecto, las de un usuario sin datos. */
    progress?: TrainingProgress | { status: number; body: unknown }
    /** Serie de /api/progress/balance/ o un error de la API. Por defecto, sin manos ni recargas. */
    balance?: BalanceSeries | { status: number; body: unknown }
    /** Error de POST /api/progress/reset/. Sin él, el borrado sale bien y Progresar queda vacío. */
    reset?: { status: number; body: unknown }
  } = {},
) {
  let nextId = 1
  const users: FakeUser[] = (opts.users ?? []).map((u) => ({
    id: nextId++,
    username: 'sandro',
    email: 'sandro@example.com',
    password: 'una-clave-larga-123',
    experience_level: 'basic',
    virtual_balance: '1000.00',
    is_active: true,
    ...u,
  }))
  const state = {
    users,
    current: opts.loggedInAs ? (users.find((u) => u.username === opts.loggedInAs) ?? null) : null,
    requests: [] as RecordedRequest[],
    academy: opts.academy ?? academyFixture(),
    game: {
      sessionId: 1,
      rules: { ...defaultRules, ...opts.game?.rules } as TableRules,
      round: opts.game?.round ?? null,
    },
    /** Emails «enviados» (activación y recuperación de contraseña). */
    outbox: [] as FakeEmail[],
    /** Enlaces de recuperación ya usados. */
    usedResetTokens: [] as string[],
    /** Tras borrar las estadísticas, Progresar responde como a un usuario sin datos. */
    statsReset: false,
    training: {
      sessions: [] as { id: number; mode: string; settings: unknown; finished: boolean; attempts: number }[],
    },
  }

  const inProgress = () => state.game.round?.status === 'in_progress'

  /** Aplica una respuesta guionizada de la mesa: guarda la ronda y el saldo del usuario. */
  const gameReply = (reply: FakeReply | undefined, okStatus: number): Response => {
    if (!reply) return json(404, { detail: 'No encontrado.' })
    if ('status' in reply && 'body' in reply) return json(reply.status, reply.body)
    state.game.round = reply
    if (state.current) state.current.virtual_balance = reply.balance
    return json(okStatus, reply)
  }

  const handleGame = (method: string, path: string, body: Record<string, unknown>): Response | null => {
    if (method === 'GET' && path === '/api/game/sessions/current/') {
      const count = opts.game?.count ?? freshCount
      return json(200, { id: state.game.sessionId, rules: state.game.rules, count, round: inProgress() ? state.game.round : null })
    }
    if (method === 'POST' && path === '/api/game/sessions/') {
      if (inProgress()) return json(409, { detail: 'Termina la ronda antes de cambiar las reglas.' })
      state.game.sessionId += 1
      state.game.rules = { ...defaultRules, ...body } as TableRules
      state.game.round = null
      return json(201, { id: state.game.sessionId, rules: state.game.rules, count: freshCount, round: null })
    }
    if (method === 'POST' && path === `/api/game/sessions/${state.game.sessionId}/rounds/`) {
      return gameReply(opts.game?.deal?.(Number(body.bet)), 201)
    }
    const action = path.match(/^\/api\/game\/rounds\/(\d+)\/actions\/$/)
    if (method === 'POST' && action) {
      const round = state.game.round
      if (!round || round.id !== Number(action[1])) return json(404, { detail: 'No encontrado.' })
      return gameReply(opts.game?.act?.(String(body.action), round), 200)
    }
    if (method === 'POST' && path === '/api/users/reload/') {
      const u = state.current!
      if (Number(u.virtual_balance) >= 1000) return json(400, { detail: 'Ya tienes 1.000 fichas o más.' })
      u.virtual_balance = '1000.00'
      return json(200, publicUser(u))
    }
    return null
  }

  const handleTraining = (method: string, path: string, body: Record<string, unknown>): Response | null => {
    const { sessions } = state.training
    if (method === 'POST' && path === '/api/training/sessions/') {
      for (const s of sessions) s.finished = true
      const session = { id: sessions.length + 1, mode: String(body.mode), settings: body.settings ?? {}, finished: false, attempts: 0 }
      sessions.push(session)
      const { id, mode, settings } = session
      return json(201, { id, mode, settings, started_at: '2026-11-27T10:00:00Z', finished_at: null })
    }
    const attempt = path.match(/^\/api\/training\/sessions\/(\d+)\/attempts\/$/)
    if (method === 'POST' && attempt) {
      const session = sessions.find((s) => s.id === Number(attempt[1]))
      if (!session) return json(404, { detail: 'No encontrado.' })
      if (session.finished) return json(409, { detail: 'Esta sesión ya ha terminado: empieza otra.' })
      const sent = body as unknown as FakeAttemptBody
      const grade = opts.training?.grade?.(sent, session.mode) ?? { expected_answer: sent.answer, is_correct: true }
      if ('status' in grade) return json(grade.status, grade.body)
      session.attempts += 1
      return json(201, {
        order: session.attempts,
        prompt: sent.prompt,
        expected_answer: grade.expected_answer,
        user_answer: sent.answer,
        is_correct: grade.is_correct,
        response_ms: sent.response_ms,
      })
    }
    return null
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
    if (method === 'GET' && path === '/api/progress/training/') {
      if (!state.current) return json(401, { detail: 'No autenticado.' })
      const progress = (!state.statsReset && opts.progress) || emptyProgress()
      return 'status' in progress ? json(progress.status, progress.body) : json(200, progress)
    }
    if (method === 'GET' && path === '/api/progress/balance/') {
      if (!state.current) return json(401, { detail: 'No autenticado.' })
      const balance = (!state.statsReset && opts.balance) || emptyBalance()
      return 'status' in balance && 'body' in balance ? json(balance.status, balance.body) : json(200, balance)
    }

    if (method === 'POST' && headers.get('X-CSRFToken') !== CSRF_TOKEN) {
      return json(403, { detail: 'CSRF Failed: CSRF token missing.' })
    }

    if (path.startsWith('/api/game/') || path === '/api/users/reload/') {
      if (!state.current) return json(401, { detail: 'No autenticado.' })
      const res = handleGame(method, path, body)
      if (res) return res
    }
    if (method === 'POST' && path === '/api/progress/reset/') {
      if (!state.current) return json(401, { detail: 'No autenticado.' })
      if (opts.reset) return json(opts.reset.status, opts.reset.body)
      state.statsReset = true
      return new Response(null, { status: 204 })
    }
    if (path.startsWith('/api/training/')) {
      if (!state.current) return json(401, { detail: 'No autenticado.' })
      const res = handleTraining(method, path, body)
      if (res) return res
    }

    if (method === 'POST' && path === '/api/users/login/') {
      const id = String(body.identifier ?? '').toLowerCase()
      const u = state.users.find((x) => x.username.toLowerCase() === id || x.email.toLowerCase() === id)
      if (!u || u.password !== body.password) {
        return json(400, { non_field_errors: ['Usuario o contraseña incorrectos.'] })
      }
      if (!u.is_active) return json(400, { non_field_errors: [INACTIVE_LOGIN], code: 'inactive' })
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
        is_active: false,
      }
      state.users.push(u)
      state.outbox.push({ to: u.email, kind: 'activation', link: `/activar/act-${u.id}` })
      return json(201, publicUser(u))
    }
    const byEmail = (email: unknown) => state.users.find((x) => x.email.toLowerCase() === String(email ?? '').toLowerCase())
    if (method === 'POST' && path === '/api/users/activate/') {
      const token = String(body.token ?? '')
      if (token.startsWith('caducado')) {
        return json(400, { detail: 'El enlace de activación ha caducado. Pide uno nuevo.', code: 'expired' })
      }
      const u = state.users.find((x) => token === `act-${x.id}`)
      if (!u) return json(400, { detail: 'El enlace de activación no es válido.', code: 'invalid' })
      if (u.is_active) return json(400, { detail: 'Esta cuenta ya está activada. Inicia sesión.', code: 'used' })
      u.is_active = true
      return json(200, { detail: 'Cuenta activada. Ya puedes iniciar sesión.' })
    }
    if (method === 'POST' && path === '/api/users/activation/resend/') {
      if (!validEmail(String(body.email ?? ''))) return json(400, { email: INVALID_EMAIL })
      const u = byEmail(body.email)
      if (u && !u.is_active) state.outbox.push({ to: u.email, kind: 'activation', link: `/activar/act-${u.id}` })
      return json(200, { detail: ACTIVATION_SENT })
    }
    if (method === 'POST' && path === '/api/users/password/forgot/') {
      if (!validEmail(String(body.email ?? ''))) return json(400, { email: INVALID_EMAIL })
      const u = byEmail(body.email)
      if (u && u.is_active) state.outbox.push({ to: u.email, kind: 'reset', link: `/restablecer/u${u.id}/reset-${u.id}` })
      return json(200, { detail: RESET_SENT })
    }
    if (method === 'POST' && path === '/api/users/password/reset/') {
      const u = state.users.find((x) => body.uid === `u${x.id}` && body.token === `reset-${x.id}`)
      if (!u || state.usedResetTokens.includes(String(body.token))) {
        return json(400, { detail: 'El enlace no es válido o ha caducado. Pide uno nuevo.', code: 'invalid_token' })
      }
      if (String(body.password ?? '').length < 8) {
        return json(400, { password: ['La contraseña es demasiado corta. Debe contener al menos 8 caracteres.'] })
      }
      u.password = String(body.password)
      state.usedResetTokens.push(String(body.token))
      return json(200, { detail: 'Contraseña cambiada. Ya puedes iniciar sesión con la nueva.' })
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
