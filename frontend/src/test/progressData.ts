import type { AttemptStats, BalanceSeries, TrainingProgress } from '../api/types'

/** Estadísticas de un ejercicio (o de una velocidad) sin intentos. */
export const noStats: AttemptStats = { attempts: 0, correct: 0, accuracy: null, avg_response_ms: null }

/** Lo que devuelve /api/progress/training/ a un usuario que aún no ha entrenado. */
export function emptyProgress(): TrainingProgress {
  return {
    running_count: {
      ...noStats,
      by_speed: [
        { speed: 'slow', ...noStats },
        { speed: 'medium', ...noStats },
        { speed: 'fast', ...noStats },
      ],
      recent_sessions: [],
    },
    true_count: { ...noStats, recent_sessions: [] },
    basic_strategy: { ...noStats, recent_sessions: [] },
  }
}

/** Lo que devuelve /api/progress/balance/ a un usuario que aún no ha jugado ni recargado. */
export function emptyBalance(): BalanceSeries {
  return { since: null, start_balance: '1000.00', hands: 0, net: '0.00', points: [] }
}
