import type { StrategyPrompt, TrueCountPrompt } from '../../api/types'

/**
 * Ejercicios aleatorios de entrenamiento. Aquí solo se generan: quien corrige es el servidor
 * (apps/training/drills.py). `rand` devuelve números en [0, 1), como Math.random.
 */
export type Rand = () => number

const RANKS = ['A', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K']
const SUITS = ['S', 'H', 'D', 'C']
const TENS = ['10', 'J', 'Q', 'K']
const SHOE_DECKS = 6

const pick = <T>(items: readonly T[], rand: Rand): T => items[Math.floor(rand() * items.length)]
const range = (from: number, to: number) => Array.from({ length: to - from + 1 }, (_, i) => from + i)

/** Cartas seguidas de un zapato de 6 barajas recién barajado. */
export function runningCountCards(n: number, rand: Rand = Math.random): string[] {
  const shoe = Array.from({ length: SHOE_DECKS }, () => SUITS.flatMap((s) => RANKS.map((r) => r + s))).flat()
  for (let i = 0; i < n; i++) {
    const j = i + Math.floor(rand() * (shoe.length - i))
    ;[shoe[i], shoe[j]] = [shoe[j], shoe[i]]
  }
  return shoe.slice(0, n)
}

/**
 * Running Count y barajas restantes de un zapato de `decks` barajas. Las restantes van en medias
 * barajas (de 0,5 a `decks` − 0,5) y el conteo sale de un True Count de −6 a +6, así que casi
 * siempre hay que redondear.
 */
export function trueCountPrompt(decks: number, rand: Rand = Math.random): TrueCountPrompt {
  const halves = Math.max(1, decks * 2 - 1)
  const decks_remaining = (1 + Math.floor(rand() * halves)) / 2
  const running_count = Math.round((rand() * 12 - 6) * decks_remaining) || 0 // sin −0
  return { running_count, decks_remaining }
}

/** Valor de blackjack de una carta ("KS" → 10, "AS" → 11). */
export function cardValue(code: string): number {
  const rank = code.slice(0, -1)
  if (rank === 'A') return 11
  return TENS.includes(rank) ? 10 : Number(rank)
}

/** Total de la mano, si es blanda (un As cuenta 11) y si es pareja. */
export function handInfo(cards: string[]): { total: number; soft: boolean; pair: boolean } {
  let total = cards.reduce((sum, c) => sum + cardValue(c), 0)
  let aces = cards.filter((c) => c.startsWith('A')).length
  while (total > 21 && aces > 0) {
    total -= 10
    aces -= 1
  }
  const pair = cards.length === 2 && cardValue(cards[0]) === cardValue(cards[1])
  return { total, soft: aces > 0, pair }
}

type Row = { kind: 'hard' | 'soft' | 'pair'; value: number }

/** Las 33 filas de la tabla: duras de 5 a 19, blandas de 13 a 20 y las 10 parejas (11 = ases). */
const ROWS: Row[] = [
  ...range(5, 19).map((value) => ({ kind: 'hard' as const, value })),
  ...range(13, 20).map((value) => ({ kind: 'soft' as const, value })),
  ...range(2, 11).map((value) => ({ kind: 'pair' as const, value })),
]

/** Columnas: 2 a 10 y el As (11). */
const UPCARD_VALUES = range(2, 11)

function card(value: number, rand: Rand): string {
  const rank = value === 11 ? 'A' : value === 10 ? pick(TENS, rand) : String(value)
  return rank + pick(SUITS, rand)
}

function handFor({ kind, value }: Row, rand: Rand): string[] {
  if (kind === 'pair') return [card(value, rand), card(value, rand)]
  let cards: string[]
  if (kind === 'soft') {
    cards = [card(11, rand), card(value - 11, rand)]
  } else {
    // Dura sin pareja: dos valores distintos de 2 a 10 que sumen el total.
    const lows = range(2, 9).filter((low) => value - low > low && value - low <= 10)
    const low = pick(lows, rand)
    cards = [card(low, rand), card(value - low, rand)]
  }
  return rand() < 0.5 ? cards : cards.reverse()
}

/** Una casilla al azar de la tabla de estrategia: fila y carta de la banca con la misma probabilidad. */
export function strategyPrompt(rand: Rand = Math.random): StrategyPrompt {
  const cards = handFor(pick(ROWS, rand), rand)
  return { cards, dealer_upcard: card(pick(UPCARD_VALUES, rand), rand) }
}
