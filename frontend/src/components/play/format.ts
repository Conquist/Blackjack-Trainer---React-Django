import type { Decision, GameAction, HiLoCount, RoundState, SurrenderMode, TableRules } from '../../api/types'
import type { Suit } from '../Card'

const SUITS: Record<string, Suit> = { S: '♠', H: '♥', D: '♦', C: '♣' }

/** "10H" → { rank: "10", suit: "♥" } */
export function parseCard(code: string): { rank: string; suit: Suit } {
  return { rank: code.slice(0, -1), suit: SUITS[code.slice(-1)] }
}

/** Fichas en español: sin decimales si es un número entero ("25"), con dos si no ("37,50"). */
export function formatAmount(n: number): string {
  const decimals = Number.isInteger(n) ? 0 : 2
  return n.toLocaleString('es-ES', { minimumFractionDigits: decimals, maximumFractionDigits: decimals })
}

function upcardLabel(code: string | null | undefined): string {
  if (!code) return 'la banca'
  const { rank } = parseCard(code)
  if (rank === 'A') return 'un As'
  return ['J', 'Q', 'K'].includes(rank) ? 'un 10' : `un ${rank}`
}

/** Mensaje bajo las acciones: qué toca hacer o cómo ha acabado la ronda. */
export function tableMessage(round: RoundState | null): string {
  if (!round) return 'Elige tu apuesta con las fichas y pulsa Repartir.'
  if (round.phase === 'insurance') return 'La banca muestra un As. ¿Quieres seguro?'
  if (round.phase === 'settled') {
    const net = Number(round.net_result)
    if (net > 0) {
      const bj = round.hands.some((h) => h.outcome === 'blackjack') ? '¡Blackjack! ' : ''
      return `${bj}Ganas ${formatAmount(net)} fichas.`
    }
    if (net < 0) return `Pierdes ${formatAmount(-net)} fichas.`
    return 'Empate: recuperas tu apuesta.'
  }
  const i = round.active_hand ?? 0
  const hand = round.hands[i]
  const prefix = round.hands.length > 1 ? `Mano ${i + 1}: ` : ''
  return `${prefix}${hand.total} ${hand.soft ? 'blando' : 'duro'} contra ${upcardLabel(round.dealer.cards[0])}. Elige una acción.`
}

/** Texto del tapete, como en la maqueta. */
export function arcText(rules: TableRules): string {
  const payout = rules.blackjack_payout.replace(':', ' a ')
  const dealer = rules.dealer_hits_soft_17 ? 'La banca pide con 17 blando' : 'La banca se planta en todos los 17'
  return `Blackjack paga ${payout} · ${dealer}`
}

/** Cómo se llama cada modo de rendición en el panel de reglas y en los ajustes de Entrenar. */
export const SURRENDER_NAMES: Record<SurrenderMode, string> = { none: 'No', early: 'Temprana', late: 'Tardía' }

export function rulesRows(r: TableRules): [string, string][] {
  return [
    ['Barajas', String(r.decks)],
    ['Banca con soft 17', r.dealer_hits_soft_17 ? 'Pide (H17)' : 'Se planta (S17)'],
    ['Doblar tras dividir', r.double_after_split ? 'Sí (DAS)' : 'No'],
    ['Rendición', SURRENDER_NAMES[r.surrender]],
    ['Seguro', r.insurance ? 'Sí' : 'No'],
    ['Pago blackjack', r.blackjack_payout],
    ['Penetración', `${Math.round(r.penetration * 100)}%`],
    ['Apuesta', `${r.min_bet} – ${r.max_bet} fichas`],
  ]
}

const ACTION_NAMES: Record<GameAction, string> = {
  hit: 'pedir',
  stand: 'plantarse',
  double: 'doblar',
  split: 'dividir',
  surrender: 'rendirse',
  insurance: 'tomar el seguro',
  no_insurance: 'no tomar el seguro',
}

function handLabel({ player_total, soft, pair }: Decision): string {
  if (pair) return soft ? 'una pareja de ases' : `una pareja de ${player_total / 2}`
  return `${player_total} ${soft ? 'blando' : 'duro'}`
}

const upcardValue = (v: number) => (v === 11 ? 'un As' : `un ${v}`)

const capitalize = (s: string) => s.charAt(0).toUpperCase() + s.slice(1)

/**
 * Corrección de la última jugada. Con la ayuda desactivada solo recuerda qué has elegido.
 */
export function decisionMessage(d: Decision, correct: boolean): string {
  const chosen = `Has elegido ${ACTION_NAMES[d.action]}.`
  if (!correct) return chosen

  // El seguro: la estrategia básica no lo toma nunca (salvo que toque rendirse).
  if (d.correct_action === 'no_insurance') {
    const advice = 'la estrategia básica dice no tomar nunca el seguro'
    return d.is_correct ? `✓ Correcto: ${advice}.` : `✗ ${capitalize(advice)}. Has elegido tomarlo.`
  }

  const situation = `con ${handLabel(d)} contra ${upcardValue(d.dealer_upcard)}`
  const advice = `la estrategia básica dice ${ACTION_NAMES[d.correct_action]}`
  return d.is_correct ? `✓ Correcto: ${situation}, ${advice}.` : `✗ ${capitalize(situation)}, ${advice}. ${chosen}`
}

const signed = (text: string, n: number) => (n > 0 ? `+${text}` : text)

/** Conteo como en la maqueta: "+3" y "+0,6". */
export function countParts({ running, true: tc }: HiLoCount): { rc: string; tc: string } {
  const value = tc === 0 ? 0 : tc // sin "-0,0"
  const text = value.toLocaleString('es-ES', { minimumFractionDigits: 1, maximumFractionDigits: 1 })
  return { rc: signed(String(running), running), tc: signed(text, value) }
}
