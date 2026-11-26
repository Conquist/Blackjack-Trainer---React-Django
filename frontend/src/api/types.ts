// Tipos que reflejan las respuestas de la API de Django.

export interface HealthResponse {
  status: 'ok'
  app: string
  pillars: string[]
}

export interface TableRules {
  decks: number
  dealer_hits_soft_17: boolean
  blackjack_payout: '3:2' | '6:5'
  double_after_split: boolean
  surrender: boolean
  max_splits: number
  penetration: number
  min_bet: number
  max_bet: number
}

export interface PillarStatus {
  pillar: string
  description: string
  ready: boolean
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

/** Errores de validación de DRF: mensajes por campo (o en `non_field_errors`). */
export type FieldErrors = Partial<Record<string, string[]>>
