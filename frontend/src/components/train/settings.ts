import type { RunningCountSettings, StrategySettings, TrueCountSettings } from '../../api/types'
import { speedInterval } from './speeds'

/** Ajustes de cada ejercicio al entrar. Los de estrategia son las reglas de la mesa por defecto. */
export const DEFAULT_SETTINGS = {
  running_count: { cards: 12, speed_ms: speedInterval('medium') } as RunningCountSettings,
  true_count: { decks: 6 } as TrueCountSettings,
  basic_strategy: { decks: 6, dealer_hits_soft_17: false, double_after_split: true, surrender: 'early' } as StrategySettings,
}

export type DrillSettings = typeof DEFAULT_SETTINGS
