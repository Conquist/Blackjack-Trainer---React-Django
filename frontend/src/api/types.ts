// Tipos que reflejan las respuestas de la API de Django.

export interface HealthResponse {
  status: 'ok'
  app: string
  pillars: string[]
}

/**
 * Rendición: sin rendición, temprana (con las dos primeras cartas, antes de que la banca mire si
 * tiene blackjack) o tardía (después de mirar; con blackjack de la banca ya no se ofrece).
 */
export type SurrenderMode = 'none' | 'early' | 'late'

export interface TableRules {
  decks: number
  dealer_hits_soft_17: boolean
  blackjack_payout: '3:2' | '6:5'
  double_after_split: boolean
  surrender: SurrenderMode
  insurance: boolean
  max_splits: number
  penetration: number
  min_bet: number
  max_bet: number
}

// --- Mesa (apps/game/serializers.py) ---

export type GameAction = 'hit' | 'stand' | 'double' | 'split' | 'surrender' | 'insurance' | 'no_insurance'

export type HandOutcome = 'pending' | 'win' | 'lose' | 'push' | 'blackjack' | 'surrender' | 'bust'

/** Mano del jugador. Las cartas son códigos de valor + palo: "AS", "10H" (palos S, H, D, C). */
export interface PlayerHand {
  cards: string[]
  total: number
  soft: boolean
  bet: string
  doubled: boolean
  outcome: HandOutcome
  payout: string | null
}

/** Conteo Hi-Lo de las cartas vistas del zapato (la carta oculta no cuenta hasta que se enseña). */
export interface HiLoCount {
  running: number
  /** Running count entre las barajas por ver, con un decimal. */
  true: number
  decks_remaining: number
}

/** Última jugada comparada con la estrategia básica. */
export interface Decision {
  action: GameAction
  correct_action: GameAction
  is_correct: boolean
  player_total: number
  soft: boolean
  pair: boolean
  /** Valor de la carta visible de la banca: 2-10, y 11 el As. */
  dealer_upcard: number
}

export interface RoundState {
  id: number
  number: number
  status: 'in_progress' | 'settled'
  phase: 'insurance' | 'player' | 'settled'
  /** La carta oculta llega como `null` hasta que se liquida la ronda. */
  dealer: { cards: (string | null)[]; total: number }
  hands: PlayerHand[]
  active_hand: number | null
  insurance_bet: string
  legal_actions: GameAction[]
  net_result: string | null
  /** Saldo del usuario tras la jugada. */
  balance: string
  /** Solo en la respuesta a una acción. */
  decision: Decision | null
  count: HiLoCount
}

export interface GameSessionState {
  id: number
  rules: TableRules
  count: HiLoCount
  /** Ronda en juego, si la hay. */
  round: RoundState | null
}

export type RulesPayload = Partial<Omit<TableRules, 'min_bet' | 'max_bet' | 'penetration' | 'max_splits'>>

// --- Entrenamiento (apps/training/serializers.py) ---

export type TrainingMode = 'running_count' | 'true_count' | 'basic_strategy'

export interface RunningCountSettings {
  cards: number
  /** Tiempo que se ve cada carta, en milisegundos. */
  speed_ms: number
}

export interface TrueCountSettings {
  /** Barajas del zapato: las restantes van de 0,5 a este número. */
  decks: number
}

/** Las reglas que cambian la jugada (las demás, como en la mesa por defecto). */
export interface StrategySettings {
  decks: number
  dealer_hits_soft_17: boolean
  double_after_split: boolean
  /** Con temprana, contra un 10 o un As se decide antes de que la banca mire; con tardía, después. */
  surrender: SurrenderMode
}

export type TrainingSettings = RunningCountSettings | TrueCountSettings | StrategySettings

export interface TrainingSession {
  id: number
  mode: TrainingMode
  settings: TrainingSettings
  started_at: string
  finished_at: string | null
}

/** Enunciados de cada ejercicio, tal como los genera el navegador. */
export interface RunningCountPrompt {
  cards: string[]
}

export interface TrueCountPrompt {
  running_count: number
  /** En medias barajas: 0,5, 1, 1,5... */
  decks_remaining: number
}

export interface StrategyPrompt {
  /** Las dos primeras cartas del jugador. */
  cards: string[]
  dealer_upcard: string
}

export type TrainingPrompt = RunningCountPrompt | TrueCountPrompt | StrategyPrompt

export interface AttemptPayload {
  prompt: TrainingPrompt
  /** Lo que escribe o elige el usuario: un conteo ("+3", "-2") o una jugada ("hit"). */
  answer: string
  response_ms: number
}

/** Intento corregido por el servidor. Los conteos van sin "+" ("3", "-2"). */
export interface TrainingAttempt {
  id: number
  order: number
  prompt: TrainingPrompt
  expected_answer: string
  user_answer: string
  is_correct: boolean
  response_ms: number
}

// --- Progresar (apps/progress/stats.py) ---

/** Aciertos y tiempo de un grupo de intentos. Sin intentos, `accuracy` y `avg_response_ms` son null. */
export interface AttemptStats {
  attempts: number
  correct: number
  /** Porcentaje con un decimal, p. ej. 66.7. */
  accuracy: number | null
  avg_response_ms: number | null
}

/** Velocidad del Running Count (`components/train/speeds.ts`). El servidor pone cada tanda en la más cercana a su `speed_ms`. */
export type SpeedBand = 'slow' | 'medium' | 'fast'

/** Una tanda: una sesión del ejercicio con sus intentos. */
export interface SessionStats extends AttemptStats {
  id: number
  started_at: string
}

export interface RunningCountSessionStats extends SessionStats {
  speed: SpeedBand
  speed_ms: number
}

export interface ExerciseProgress<S extends SessionStats = SessionStats> extends AttemptStats {
  /** Las 10 últimas tandas con intentos, de la más antigua a la más reciente. */
  recent_sessions: S[]
}

export interface TrainingProgress {
  running_count: ExerciseProgress<RunningCountSessionStats> & {
    /** Siempre las tres velocidades, en orden: lenta, media y rápida. */
    by_speed: (AttemptStats & { speed: SpeedBand })[]
  }
  true_count: ExerciseProgress
  basic_strategy: ExerciseProgress
}

/** Una mano liquidada: su resultado neto, el acumulado desde la recarga y el saldo que quedó. Importes en fichas. */
export interface BalancePoint {
  round: number
  settled_at: string
  net: string
  cumulative: string
  balance: string
}

/** Ganancias y pérdidas de la mesa desde la última recarga (apps/progress/balance.py). */
export interface BalanceSeries {
  /** Fecha de la última recarga; null si nunca ha recargado (cuenta desde el principio). */
  since: string | null
  start_balance: string
  hands: number
  net: string
  /** Las manos, de la más antigua a la más reciente. */
  points: BalancePoint[]
}

// --- Usuarios y sesión (apps/users/serializers.py) ---

export type ExperienceLevel = 'none' | 'basic' | 'counter'

export interface User {
  id: number
  username: string
  email: string
  experience_level: ExperienceLevel
  /** Decimal serializado como texto, p. ej. "1000.00". */
  virtual_balance: string
}

export interface LoginPayload {
  /** Nombre de usuario o email. */
  identifier: string
  password: string
  remember: boolean
}

export interface RegisterPayload {
  username: string
  email: string
  password: string
  experience_level: ExperienceLevel
  accept_terms: boolean
}

/** Respuesta con un mensaje (activación, reenvío y recuperación de contraseña). */
export interface DetailResponse {
  detail: string
}

/**
 * Códigos de error de la cuenta: `inactive` (login sin activar), `invalid`/`expired`/`used`
 * (enlace de activación) e `invalid_token` (enlace de recuperación de contraseña).
 */
export type AccountErrorCode = 'inactive' | 'invalid' | 'expired' | 'used' | 'invalid_token'

export interface ResetPasswordPayload {
  uid: string
  token: string
  password: string
}

/** Errores de validación de DRF: mensajes por campo (o en `non_field_errors`). */
export type FieldErrors = Partial<Record<string, string[]>>

// --- Academia (apps/academy/serializers.py) ---

export interface LessonSummary {
  slug: string
  title: string
  order: number
  reading_minutes: number
}

export interface LevelIndex {
  number: number
  title: string
  slug: string
  lessons: LessonSummary[]
}

/** Test opcional de una lección. Se corrige en el navegador; `options` y `answer` van sin signo. */
export interface LessonQuiz {
  question: string
  cards: string[]
  options: number[]
  answer: number
  explanation_ok: string
  explanation_ko: string
}

export interface LessonLink {
  slug: string
  title: string
}

/** Bloque del cuerpo de una lección: un párrafo o una lista. */
export type LessonBlock = string | { type: 'list'; items: string[] }

export interface LessonDetail extends LessonSummary {
  body: LessonBlock[]
  /** Clave de components/academy/illustrations.tsx ('' si no tiene). */
  illustration: string
  quiz: LessonQuiz | null
  level: Omit<LevelIndex, 'lessons'>
  previous: LessonLink | null
  next: LessonLink | null
}
