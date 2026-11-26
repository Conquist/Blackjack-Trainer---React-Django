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
