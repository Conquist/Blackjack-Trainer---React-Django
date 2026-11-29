import type {
  AttemptPayload,
  FieldErrors,
  GameAction,
  GameSessionState,
  HealthResponse,
  LessonDetail,
  LevelIndex,
  LoginPayload,
  RegisterPayload,
  RoundState,
  RulesPayload,
  TableRules,
  TrainingAttempt,
  TrainingMode,
  TrainingProgress,
  BalanceSeries,
  DetailResponse,
  ResetPasswordPayload,
  TrainingSession,
  TrainingSettings,
  User,
} from './types'

// Por defecto, mismo origen: en desarrollo el proxy de Vite y en Docker nginx llevan /api a Django.
const API_URL = import.meta.env.VITE_API_URL ?? '/api'

/**
 * Error de la API con su código HTTP, los mensajes de validación por campo (si los hay) y el
 * código de error de la cuenta (`code`, p. ej. "inactive"), que no es un campo.
 */
export class ApiError extends Error {
  readonly status: number
  readonly fields: FieldErrors
  readonly code: string | null

  constructor(status: number, body: unknown) {
    const { code, ...rest } = body && typeof body === 'object' ? (body as Record<string, unknown>) : {}
    const fields = body && typeof body === 'object' && !('detail' in body) ? (rest as FieldErrors) : {}
    const detail =
      body && typeof body === 'object' && 'detail' in body ? String((body as { detail: unknown }).detail) : null
    // Sin "detail" (errores por campo de DRF), se muestra el primero de ellos.
    const firstField = Object.values(fields).find((msgs) => msgs?.length)?.[0]
    super(detail ?? firstField ?? `Error ${status} en la API`)
    this.name = 'ApiError'
    this.status = status
    this.fields = fields
    this.code = typeof code === 'string' ? code : null
  }
}

function readCookie(name: string): string | null {
  const match = document.cookie.split('; ').find((c) => c.startsWith(`${name}=`))
  return match ? decodeURIComponent(match.slice(name.length + 1)) : null
}

/** Devuelve el token CSRF de la cookie; si aún no existe, se lo pide a Django. */
async function csrfToken(): Promise<string> {
  const existing = readCookie('csrftoken')
  if (existing) return existing
  await request('GET', '/users/csrf/')
  return readCookie('csrftoken') ?? ''
}

async function request<T>(method: 'GET' | 'POST', path: string, body?: unknown): Promise<T> {
  const headers: Record<string, string> = { Accept: 'application/json' }
  if (method !== 'GET') {
    headers['Content-Type'] = 'application/json'
    headers['X-CSRFToken'] = await csrfToken()
  }
  const res = await fetch(`${API_URL}${path}`, {
    method,
    headers,
    credentials: 'include',
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  const text = await res.text()
  const data: unknown = text ? JSON.parse(text) : undefined
  if (!res.ok) throw new ApiError(res.status, data)
  return data as T
}

const get = <T>(path: string) => request<T>('GET', path)
const post = <T>(path: string, body?: unknown) => request<T>('POST', path, body)

export const api = {
  health: () => get<HealthResponse>('/health/'),
  auth: {
    me: () => get<User>('/users/me/'),
    login: (payload: LoginPayload) => post<User>('/users/login/', payload),
    /** Crea la cuenta inactiva y envía el email de activación (no inicia sesión). */
    register: (payload: RegisterPayload) => post<User>('/users/register/', payload),
    activate: (token: string) => post<DetailResponse>('/users/activate/', { token }),
    resendActivation: (email: string) => post<DetailResponse>('/users/activation/resend/', { email }),
    /** Responde igual exista o no la cuenta. */
    forgotPassword: (email: string) => post<DetailResponse>('/users/password/forgot/', { email }),
    resetPassword: (payload: ResetPasswordPayload) => post<DetailResponse>('/users/password/reset/', payload),
    logout: () => post<void>('/users/logout/'),
    reload: () => post<User>('/users/reload/'),
  },
  game: {
    defaultRules: () => get<TableRules>('/game/rules/'),
    current: () => get<GameSessionState>('/game/sessions/current/'),
    newSession: (rules: RulesPayload) => post<GameSessionState>('/game/sessions/', rules),
    deal: (sessionId: number, bet: number) => post<RoundState>(`/game/sessions/${sessionId}/rounds/`, { bet }),
    act: (roundId: number, action: GameAction) => post<RoundState>(`/game/rounds/${roundId}/actions/`, { action }),
  },
  academy: {
    levels: () => get<LevelIndex[]>('/academy/levels/'),
    lesson: (slug: string) => get<LessonDetail>(`/academy/lessons/${encodeURIComponent(slug)}/`),
  },
  training: {
    /** Empieza una sesión del ejercicio (cierra la anterior). */
    start: (mode: TrainingMode, settings: TrainingSettings) =>
      post<TrainingSession>('/training/sessions/', { mode, settings }),
    /** Envía un intento: el servidor lo corrige y lo guarda con su tiempo. */
    answer: (sessionId: number, attempt: AttemptPayload) =>
      post<TrainingAttempt>(`/training/sessions/${sessionId}/attempts/`, attempt),
  },
  progress: {
    /** Aciertos y tiempos de los ejercicios de Entrenar, con sus 10 últimas tandas. */
    training: () => get<TrainingProgress>('/progress/training/'),
    /** Resultado acumulado mano a mano desde la última recarga de saldo. */
    balance: () => get<BalanceSeries>('/progress/balance/'),
    /** Borra las tandas de Entrenar y el historial de la mesa (el saldo y las reglas se quedan). */
    reset: () => post<void>('/progress/reset/'),
  },
}
