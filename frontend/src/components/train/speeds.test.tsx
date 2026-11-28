import { act, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { TrainPage } from '../../pages/TrainPage'
import { DEFAULT_SETTINGS } from './settings'
import { SPEED_LEVELS, speedInterval, speedLabel } from './speeds'

describe('Velocidades del Running Count', () => {
  it.each([
    ['slow', 1600],
    ['medium', 1200],
    ['fast', 700],
  ] as const)('el nivel "%s" saca una carta cada %i ms', (level, ms) => {
    expect(speedInterval(level)).toBe(ms)
  })

  it('van de la más lenta a la más rápida, con su nombre y sus segundos', () => {
    expect(SPEED_LEVELS).toEqual(['slow', 'medium', 'fast'])
    expect(SPEED_LEVELS.map(speedLabel)).toEqual(['Lenta · 1,6 s', 'Media · 1,2 s', 'Rápida · 0,7 s'])
  })

  it('por defecto, la media', () => {
    expect(DEFAULT_SETTINGS.running_count.speed_ms).toBe(1200)
  })
})

describe('Ritmo de las cartas en Entrenar', () => {
  // Temporizadores falsos sin avance real: el reloj solo se mueve cuando lo dice el test. Por eso se
  // usa fireEvent (síncrono): userEvent espera un setTimeout que aquí no llegaría a dispararse.
  beforeEach(() => {
    vi.useFakeTimers()
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  const stage = () => screen.getByRole('region', { name: 'Ejercicio' })
  const counter = () => within(stage()).getByText(/^Carta \d+ de \d+$|^¿Cuál es el Running Count\?$/).textContent
  const tick = (ms: number) => act(() => vi.advanceTimersByTime(ms))
  const choose = (field: string, option: string) => {
    const select = screen.getByLabelText(field)
    const { value } = within(select).getByRole<HTMLOptionElement>('option', { name: option })
    fireEvent.change(select, { target: { value } })
  }

  it.each([
    ['Lenta · 1,6 s', 1600],
    ['Media · 1,2 s', 1200],
    ['Rápida · 0,7 s', 700],
  ])('con «%s», cada carta dura %i ms exactos', (label, ms) => {
    render(<TrainPage />)

    choose('Velocidad', label)
    choose('Cartas', '8')
    expect(screen.getByLabelText('Velocidad')).toHaveDisplayValue(label)
    fireEvent.click(screen.getByRole('button', { name: 'Empezar' }))

    for (let card = 1; card <= 8; card++) {
      expect(counter()).toBe(`Carta ${card} de 8`)
      tick(ms - 1)
      expect(counter()).toBe(`Carta ${card} de 8`)
      tick(1)
    }
    expect(counter()).toBe('¿Cuál es el Running Count?')
  })
})
