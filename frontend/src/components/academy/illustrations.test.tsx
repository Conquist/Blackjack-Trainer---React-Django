import { render, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { Illustration } from './illustrations'

// Contrato con el backend: las claves que carga `seed_academy` (apps/academy/tests/test_seed.py).
const SEEDED_KEYS = [
  'objective-hands',
  'card-values',
  'dealer-flow',
  'hit-stand',
  'double-down',
  'split-pair',
  'surrender',
  'insurance',
  'deck-count',
  'soft-17',
  'payout',
  'table-options',
  'hole-card',
  'house-rules',
  'deck-odds',
  'strategy-grid',
  'strategy-hard',
  'strategy-soft',
  'strategy-pairs',
  'surrender-spots',
  'bet-unit',
  'house-edge',
  'rich-shoe',
  'hilo-values',
  'running-tally',
  'true-count',
  'bet-ramp',
  'insurance-tc3',
  'sixteen-vs-ten',
]

describe('Ilustraciones de la academia', () => {
  it.each(SEEDED_KEYS)('"%s" se pinta como imagen con descripción', (key) => {
    render(<Illustration name={key} />)

    const img = screen.getByRole('img')
    expect(img.getAttribute('aria-label')?.trim()).toBeTruthy()
    expect(img).not.toBeEmptyDOMElement()
  })

  it('todas las descripciones son distintas', () => {
    const labels = SEEDED_KEYS.map((key) => {
      const { unmount } = render(<Illustration name={key} />)
      const label = screen.getByRole('img').getAttribute('aria-label')
      unmount()
      return label
    })
    expect(new Set(labels).size).toBe(SEEDED_KEYS.length)
  })

  it('una clave desconocida no pinta nada', () => {
    const { container } = render(<Illustration name="no-existe" />)
    expect(container).toBeEmptyDOMElement()
  })

  it('"hilo-values" muestra los tres grupos con sus cartas', () => {
    render(<Illustration name="hilo-values" />)

    const plus = screen.getByRole('group', { name: '+1' })
    const zero = screen.getByRole('group', { name: '0' })
    const minus = screen.getByRole('group', { name: '−1' })

    expect(within(plus).getByText('Cartas bajas: favorecen a la banca.')).toBeInTheDocument()
    expect(within(zero).getByText('Neutras: no cambian el conteo.')).toBeInTheDocument()
    expect(within(minus).getByText('Altas: favorecen al jugador.')).toBeInTheDocument()

    const ranks = (g: HTMLElement) => within(g).getAllByTestId('card-rank').map((r) => r.textContent)
    expect(ranks(plus)).toEqual(['2', '3', '4', '5', '6'])
    expect(ranks(zero)).toEqual(['7', '8', '9'])
    expect(ranks(minus)).toEqual(['10', 'J', 'Q', 'K', 'A'])
  })

  it('"running-tally" acumula el Running Count carta a carta', () => {
    render(<Illustration name="running-tally" />)

    // K, 4, 7, 2, A, 5, 6 → −1, 0, 0, +1, 0, +1, +2
    const steps = screen.getAllByTestId('tally-rc').map((s) => s.textContent)
    expect(steps).toEqual(['−1', '0', '0', '+1', '0', '+1', '+2'])
  })
})

/*
 * Estrategia básica para 6 barajas, S17, blackjack 3:2, doblar con dos cartas cualesquiera,
 * doblar tras separar y rendición temprana (las reglas por defecto de apps/game/rules.py).
 * Columnas: carta visible de la banca 2, 3, 4, 5, 6, 7, 8, 9, 10, A.
 */
const row = (header: string, moves: string) => [header, ...moves.split(' ')]
const HARD = [
  row('5–7', 'P P P P P P P P P R'),
  row('8', 'P P P P P P P P P P'),
  row('9', 'P D D D D P P P P P'),
  row('10', 'D D D D D D D D P P'),
  row('11', 'D D D D D D D D D P'),
  row('12', 'P P Pl Pl Pl P P P P R'),
  row('13', 'Pl Pl Pl Pl Pl P P P P R'),
  row('14', 'Pl Pl Pl Pl Pl P P P R R'),
  row('15', 'Pl Pl Pl Pl Pl P P P R R'),
  row('16', 'Pl Pl Pl Pl Pl P P R R R'),
  row('17', 'Pl Pl Pl Pl Pl Pl Pl Pl Pl Rpl'),
  row('18–20', 'Pl Pl Pl Pl Pl Pl Pl Pl Pl Pl'),
]
const SOFT = [
  row('A,2', 'P P P D D P P P P P'),
  row('A,3', 'P P P D D P P P P P'),
  row('A,4', 'P P D D D P P P P P'),
  row('A,5', 'P P D D D P P P P P'),
  row('A,6', 'P D D D D P P P P P'),
  row('A,7', 'Pl Dp Dp Dp Dp Pl Pl P P P'),
  row('A,8', 'Pl Pl Pl Pl Pl Pl Pl Pl Pl Pl'),
  row('A,9', 'Pl Pl Pl Pl Pl Pl Pl Pl Pl Pl'),
]
const PAIRS = [
  row('2,2', 'S S S S S S P P P P'),
  row('3,3', 'S S S S S S P P P R'),
  row('4,4', 'P P P S S P P P P P'),
  row('5,5', 'D D D D D D D D P P'),
  row('6,6', 'S S S S S P P P P R'),
  row('7,7', 'S S S S S S P P R R'),
  row('8,8', 'S S S S S S S S RS RS'),
  row('9,9', 'S S S S S Pl S S Pl Pl'),
  row('10,10', 'Pl Pl Pl Pl Pl Pl Pl Pl Pl Pl'),
  row('A,A', 'S S S S S S S S S S'),
]
const UPCARDS = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'A']

function readTable(table: HTMLElement) {
  return within(table)
    .getAllByRole('row')
    .filter((r) => within(r).queryByRole('rowheader'))
    .map((r) => [
      within(r).getByRole('rowheader').textContent,
      ...within(r).getAllByRole('cell').map((c) => c.textContent),
    ])
}

describe('Tabla de estrategia básica', () => {
  it('"strategy-grid" tiene la tabla entera: duras, blandas y pares', () => {
    render(<Illustration name="strategy-grid" />)

    const tables = screen.getAllByRole('table')
    expect(tables.map((t) => t.querySelector('caption')?.textContent)).toEqual([
      'Manos duras',
      'Manos blandas',
      'Pares',
    ])
    for (const t of tables) {
      expect(within(t).getAllByRole('columnheader').map((h) => h.textContent)).toEqual(UPCARDS)
    }
    expect(readTable(screen.getByRole('table', { name: 'Manos duras' }))).toEqual(HARD)
    expect(readTable(screen.getByRole('table', { name: 'Manos blandas' }))).toEqual(SOFT)
    expect(readTable(screen.getByRole('table', { name: 'Pares' }))).toEqual(PAIRS)
  })

  it('deja claro para qué variante del blackjack es', () => {
    render(<Illustration name="strategy-grid" />)

    const variant = screen.getByText(/^Tabla para:/)
    for (const rule of [
      '6 barajas',
      'la banca se planta con 17 blando (S17)',
      'blackjack 3:2',
      'doblar con dos cartas cualesquiera',
      'doblar tras separar',
      'rendición temprana',
      'la banca mira si tiene blackjack',
    ]) {
      expect(variant).toHaveTextContent(rule)
    }
  })

  it('explica cada jugada en la leyenda', () => {
    render(<Illustration name="strategy-grid" />)

    const legend = screen.getByRole('list', { name: 'Leyenda' })
    expect(within(legend).getAllByRole('listitem').map((li) => li.textContent)).toEqual([
      'P Pedir',
      'Pl Plantarse',
      'D Doblar (si no se puede, pedir)',
      'Dp Doblar (si no se puede, plantarse)',
      'S Separar',
      'R Rendirse (si no se puede, pedir)',
      'Rpl Rendirse (si no se puede, plantarse)',
      'RS Rendirse (si no se puede, separar)',
    ])
  })

  it('explica qué hacer si la banca ya ha mirado y qué cambia con H17', () => {
    render(<Illustration name="strategy-grid" />)

    expect(
      screen.getByText(
        'Las R son de rendición temprana, antes de que la banca mire si tiene blackjack. Si ya ha mirado ' +
          '(rendición tardía), ríndete solo con 16 contra 9, 10 o As y con 15 contra 10; en las demás, haz la segunda opción.',
      ),
    ).toBeInTheDocument()
    expect(screen.getByText(/En las mesas H17 .* cambian cuatro casillas/)).toBeInTheDocument()
  })

  it.each([
    ['strategy-hard', 'Manos duras', HARD],
    ['strategy-soft', 'Manos blandas', SOFT],
    ['strategy-pairs', 'Pares', PAIRS],
  ])('"%s" muestra solo su bloque, con la variante y la leyenda', (key, name, rows) => {
    render(<Illustration name={key} />)

    expect(screen.getAllByRole('table')).toHaveLength(1)
    expect(readTable(screen.getByRole('table', { name }))).toEqual(rows)
    expect(screen.getByText(/^Tabla para:/)).toBeInTheDocument()
    expect(screen.getByRole('list', { name: 'Leyenda' })).toBeInTheDocument()
  })
})

describe('Probabilidades según el número de barajas', () => {
  it('"deck-odds" pinta la tabla de Wizard of Odds con sus reglas', () => {
    render(<Illustration name="deck-odds" />)

    const table = screen.getByRole('table', { name: 'Según el número de barajas' })
    expect(within(table).getAllByRole('columnheader').map((h) => h.textContent)).toEqual([
      'Barajas',
      'Te sale blackjack',
      'Ventaja de la casa',
    ])
    const rows = within(table)
      .getAllByRole('row')
      .slice(1)
      .map((r) => [within(r).getByRole('rowheader').textContent, ...within(r).getAllByRole('cell').map((c) => c.textContent)])
    expect(rows).toEqual([
      ['1', '4,83 %', '0,01 %'],
      ['2', '4,78 %', '0,34 %'],
      ['4', '4,76 %', '0,50 %'],
      ['6', '4,75 %', '0,55 %'],
      ['8', '4,75 %', '0,58 %'],
    ])
    expect(screen.getByText(/^Con H17, blackjack 3:2, doblar tras separar y sin rendición/)).toBeInTheDocument()
  })
})

describe('Ventaja de la casa', () => {
  it('"house-edge" pinta lo negativo hacia la izquierda y lo positivo hacia la derecha', () => {
    render(<Illustration name="house-edge" />)

    const rows = screen.getAllByTestId('edge-row').map((r) => ({
      label: within(r).getByTestId('edge-label').textContent,
      value: within(r).getByTestId('edge-value').textContent,
      left: within(r).queryByTestId('bar-left'),
      right: within(r).queryByTestId('bar-right'),
    }))

    expect(rows.map(({ label, value }) => [label, value])).toEqual([
      ['Sin estrategia', '−2,0 %'],
      ['Estrategia básica', '−0,4 %'],
      ['Con conteo Hi-Lo', '+1,0 %'],
    ])
    // Escala: el valor absoluto mayor (2,0) ocupa toda su mitad.
    expect(rows[0].left).toHaveStyle({ width: '100%' })
    expect(rows[0].right).toBeNull()
    expect(rows[1].left).toHaveStyle({ width: '20%' })
    expect(rows[1].right).toBeNull()
    expect(rows[2].right).toHaveStyle({ width: '50%' })
    expect(rows[2].left).toBeNull()
  })
})
