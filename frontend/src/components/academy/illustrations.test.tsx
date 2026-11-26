import { render, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { Illustration } from './illustrations'

// Contrato con el backend: las claves que carga `seed_academy` (apps/academy/tests/test_seed.py).
const SEEDED_KEYS = [
  'objective-hands',
  'card-values',
  'dealer-flow',
  'strategy-grid',
  'double-split',
  'surrender',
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

  it('"strategy-grid" incluye la leyenda de jugadas', () => {
    render(<Illustration name="strategy-grid" />)

    for (const text of ['Pedir', 'Plantarse', 'Doblar', 'Rendirse']) {
      expect(screen.getByText(text, { exact: false })).toBeInTheDocument()
    }
  })
})
