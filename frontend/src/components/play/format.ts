import type { RoundState, TableRules } from '../../api/types'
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

export function rulesRows(r: TableRules): [string, string][] {
  return [
    ['Barajas', String(r.decks)],
    ['Banca con soft 17', r.dealer_hits_soft_17 ? 'Pide (H17)' : 'Se planta (S17)'],
    ['Doblar tras dividir', r.double_after_split ? 'Sí (DAS)' : 'No'],
    ['Rendición', r.surrender ? 'Temprana' : 'No'],
    ['Seguro', r.insurance ? 'Sí' : 'No'],
    ['Pago blackjack', r.blackjack_payout],
    ['Penetración', `${Math.round(r.penetration * 100)}%`],
    ['Apuesta', `${r.min_bet} – ${r.max_bet} fichas`],
  ]
}
