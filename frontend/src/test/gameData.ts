import type { HiLoCount, PlayerHand, RoundState, TableRules } from '../api/types'

/** Reglas por defecto de la plataforma (apps/game/rules.py). */
export const defaultRules: TableRules = {
  decks: 6,
  dealer_hits_soft_17: false,
  blackjack_payout: '3:2',
  double_after_split: true,
  surrender: 'early',
  insurance: true,
  max_splits: 3,
  penetration: 0.75,
  min_bet: 10,
  max_bet: 500,
}

/** Conteo de un zapato de 6 barajas sin empezar. */
export const freshCount: HiLoCount = { running: 0, true: 0, decks_remaining: 6 }

export function hand(overrides: Partial<PlayerHand> = {}): PlayerHand {
  return {
    cards: ['6C', '5H'],
    total: 11,
    soft: false,
    bet: '25.00',
    doubled: false,
    outcome: 'pending',
    payout: null,
    ...overrides,
  }
}

/** Ronda de la maqueta: 11 duro (6♣ 5♥) contra un 6 de la banca, apuesta de 25. */
export function roundState(overrides: Partial<RoundState> = {}): RoundState {
  return {
    id: 7,
    number: 1,
    status: 'in_progress',
    phase: 'player',
    dealer: { cards: ['6D', null], total: 6 },
    hands: [hand()],
    active_hand: 0,
    insurance_bet: '0.00',
    legal_actions: ['hit', 'stand', 'double', 'surrender'],
    net_result: null,
    balance: '975.00',
    decision: null,
    count: freshCount,
    ...overrides,
  }
}

/** La ronda de la maqueta tras doblar: la banca se pasa y ganas 50 fichas. */
export function settledAfterDouble(overrides: Partial<RoundState> = {}): RoundState {
  return roundState({
    status: 'settled',
    phase: 'settled',
    dealer: { cards: ['6D', '10S', '9C'], total: 25 },
    hands: [hand({ cards: ['6C', '5H', '10H'], total: 21, bet: '50.00', doubled: true, outcome: 'win', payout: '100.00' })],
    active_hand: null,
    legal_actions: [],
    net_result: '50.00',
    balance: '1050.00',
    ...overrides,
  })
}
