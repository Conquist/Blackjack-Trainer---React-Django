import { describe, expect, it } from 'vitest'
import { runningCountCards, strategyPrompt, trueCountPrompt } from './generators'

/** Números pseudoaleatorios con semilla (mulberry32): los tests salen siempre igual. */
function seeded(seed: number): () => number {
  let a = seed
  return () => {
    a = (a + 0x6d2b79f5) | 0
    let t = Math.imul(a ^ (a >>> 15), 1 | a)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

const CARD = /^(A|[2-9]|10|J|Q|K)[SHDC]$/
const rank = (code: string) => code.slice(0, -1)
const value = (code: string) => {
  const r = rank(code)
  if (r === 'A') return 11
  return ['10', 'J', 'Q', 'K'].includes(r) ? 10 : Number(r)
}

/** Fila de la tabla de estrategia de una mano de dos cartas (las figuras valen 10). */
function row(cards: string[]): string {
  const [a, b] = cards.map(value)
  if (a === b) return `pareja ${a === 11 ? 'A' : a}`
  if (a === 11 || b === 11) return `blanda ${a + b}`
  return `dura ${a + b}`
}

const column = (code: string) => (value(code) === 11 ? 'A' : String(value(code)))
const range = (from: number, to: number) => Array.from({ length: to - from + 1 }, (_, i) => from + i)

describe('Running Count', () => {
  it('saca el número de cartas pedido, todas válidas', () => {
    for (const n of [8, 12, 20]) {
      const cards = runningCountCards(n, seeded(n))
      expect(cards).toHaveLength(n)
      for (const c of cards) expect(c).toMatch(CARD)
    }
  })

  it('salen todos los valores y todos los palos', () => {
    const rand = seeded(1)
    const seen = Array.from({ length: 50 }, () => runningCountCards(20, rand)).flat()
    expect(new Set(seen.map(rank)).size).toBe(13)
    expect(new Set(seen.map((c) => c.slice(-1))).size).toBe(4)
  })
})

describe('True Count', () => {
  it('el Running Count es entero y las barajas restantes van en medias barajas dentro del zapato', () => {
    const rand = seeded(2)
    for (const decks of [2, 6, 8]) {
      for (let i = 0; i < 300; i++) {
        const p = trueCountPrompt(decks, rand)
        expect(Number.isInteger(p.running_count)).toBe(true)
        expect(Math.abs(p.running_count)).toBeLessThan(100)
        expect(Number.isInteger(p.decks_remaining * 2)).toBe(true)
        expect(p.decks_remaining).toBeGreaterThanOrEqual(0.5)
        expect(p.decks_remaining).toBeLessThanOrEqual(decks)
      }
    }
  })

  it('salen conteos positivos y negativos, barajas variadas y divisiones que hay que redondear', () => {
    const rand = seeded(3)
    const prompts = Array.from({ length: 300 }, () => trueCountPrompt(6, rand))
    expect(prompts.some((p) => p.running_count > 0)).toBe(true)
    expect(prompts.some((p) => p.running_count < 0)).toBe(true)
    expect(new Set(prompts.map((p) => p.decks_remaining)).size).toBeGreaterThanOrEqual(8)
    expect(prompts.some((p) => !Number.isInteger(p.running_count / p.decks_remaining))).toBe(true)
  })
})

describe('Estrategia básica', () => {
  it('cada ejercicio es una mano de dos cartas válidas (sin blackjack) contra una carta de la banca', () => {
    const rand = seeded(4)
    for (let i = 0; i < 2000; i++) {
      const { cards, dealer_upcard } = strategyPrompt(rand)
      expect(cards).toHaveLength(2)
      for (const c of cards) expect(c).toMatch(CARD)
      expect(dealer_upcard).toMatch(CARD)
      expect(value(cards[0]) + value(cards[1])).not.toBe(21)
    }
  })

  it('salen todas las casillas de la tabla: 33 filas por 10 cartas de la banca', () => {
    const rand = seeded(5)
    const cells = new Set<string>()
    for (let i = 0; i < 20000; i++) {
      const p = strategyPrompt(rand)
      cells.add(`${row(p.cards)} contra ${column(p.dealer_upcard)}`)
    }
    const rows = [
      ...range(5, 19).map((t) => `dura ${t}`),
      ...range(13, 20).map((t) => `blanda ${t}`),
      ...['2', '3', '4', '5', '6', '7', '8', '9', '10', 'A'].map((v) => `pareja ${v}`),
    ]
    const columns = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'A']
    const expected = rows.flatMap((r) => columns.map((c) => `${r} contra ${c}`))
    expect(rows).toHaveLength(33)
    expect([...cells].sort()).toEqual(expected.sort())
  })

  it('las cartas de 10 de la banca salen con todas las figuras', () => {
    const rand = seeded(6)
    const tens = new Set<string>()
    for (let i = 0; i < 2000; i++) {
      const up = strategyPrompt(rand).dealer_upcard
      if (value(up) === 10) tens.add(rank(up))
    }
    expect([...tens].sort()).toEqual(['10', 'J', 'K', 'Q'])
  })
})
