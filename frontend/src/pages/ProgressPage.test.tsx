import { screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import type { TrainingProgress } from '../api/types'
import { createFakeBackend } from '../test/fakeBackend'
import { emptyProgress, noStats } from '../test/progressData'
import { renderApp } from '../test/renderApp'

/** Un usuario que ha entrenado los tres ejercicios. Las tandas van de la más antigua a la más reciente. */
const progress: TrainingProgress = {
  running_count: {
    attempts: 16,
    correct: 13,
    accuracy: 81.3,
    avg_response_ms: 5200,
    by_speed: [
      { speed: 'slow', attempts: 10, correct: 9, accuracy: 90, avg_response_ms: 5000 },
      { speed: 'medium', attempts: 6, correct: 4, accuracy: 66.7, avg_response_ms: 5500 },
      { speed: 'fast', ...noStats },
    ],
    recent_sessions: [
      { id: 1, started_at: '2026-11-25T12:00:00Z', attempts: 10, correct: 9, accuracy: 90, avg_response_ms: 5000, speed: 'slow', speed_ms: 1600 },
      { id: 4, started_at: '2026-11-26T12:00:00Z', attempts: 6, correct: 4, accuracy: 66.7, avg_response_ms: 5500, speed: 'medium', speed_ms: 1200 },
    ],
  },
  true_count: {
    attempts: 12,
    correct: 9,
    accuracy: 75,
    avg_response_ms: 3240,
    recent_sessions: [
      { id: 2, started_at: '2026-11-25T12:00:00Z', attempts: 5, correct: 4, accuracy: 80, avg_response_ms: 4100 },
      { id: 5, started_at: '2026-11-26T12:00:00Z', attempts: 4, correct: 3, accuracy: 75, avg_response_ms: 3000 },
      { id: 7, started_at: '2026-11-27T12:00:00Z', attempts: 3, correct: 2, accuracy: 66.7, avg_response_ms: 2300 },
    ],
  },
  basic_strategy: {
    attempts: 50,
    correct: 42,
    accuracy: 84,
    avg_response_ms: 2100,
    recent_sessions: [
      { id: 3, started_at: '2026-11-26T12:00:00Z', attempts: 20, correct: 15, accuracy: 75, avg_response_ms: 2500 },
      { id: 6, started_at: '2026-11-27T12:00:00Z', attempts: 30, correct: 27, accuracy: 90, avg_response_ms: 1833 },
    ],
  },
}

async function openProgress(data: TrainingProgress | { status: number; body: unknown } = progress) {
  createFakeBackend({ users: [{ username: 'sandro' }], loggedInAs: 'sandro', progress: data })
  renderApp('/progresar')
  await screen.findByRole('heading', { level: 1, name: 'Tu progreso' })
}

/** Sección de un ejercicio, cuando ya han llegado los datos. */
const section = (name: string) => screen.findByRole('region', { name })
const kpi = (el: HTMLElement, label: string) => within(el).getByRole('group', { name: label })
const chart = (el: HTMLElement) => within(el).getByRole('img')
/** Texto de cada punto de la gráfica, en orden. */
const points = (el: HTMLElement) => within(chart(el)).getAllByTitle(/ · /).map((t) => t.textContent)

describe('Pantalla Progresar', () => {
  it('tiene el título de la maqueta y una sección por ejercicio', async () => {
    await openProgress()

    // «Progresar» es el antetítulo (la barra lateral también lo nombra).
    const title = screen.getByRole('heading', { level: 1, name: 'Tu progreso' })
    expect(title.previousElementSibling).toHaveTextContent('Progresar')
    expect(await section('Running Count')).toBeInTheDocument()
    expect(await section('True Count')).toBeInTheDocument()
    expect(await section('Estrategia básica')).toBeInTheDocument()
  })

  it('Running Count: precisión media en cada velocidad', async () => {
    await openProgress()
    const rc = await section('Running Count')

    expect(kpi(rc, 'Lenta · 1,6 s')).toHaveTextContent('90%')
    expect(kpi(rc, 'Lenta · 1,6 s')).toHaveTextContent('9 de 10 aciertos')
    expect(kpi(rc, 'Media · 1,2 s')).toHaveTextContent('67%')
    expect(kpi(rc, 'Media · 1,2 s')).toHaveTextContent('4 de 6 aciertos')
    // Sin intentos a esa velocidad, ni porcentaje ni cero.
    expect(kpi(rc, 'Rápida · 0,7 s')).toHaveTextContent('—')
    expect(kpi(rc, 'Rápida · 0,7 s')).toHaveTextContent('Sin intentos')
  })

  it('True Count: tiempo medio de respuesta', async () => {
    await openProgress()
    const tc = await section('True Count')

    expect(kpi(tc, 'Tiempo medio de respuesta')).toHaveTextContent('3,2 s')
    expect(kpi(tc, 'Tiempo medio de respuesta')).toHaveTextContent('12 intentos')
  })

  it('Estrategia básica: porcentaje de aciertos', async () => {
    await openProgress()
    const bs = await section('Estrategia básica')

    expect(kpi(bs, 'Aciertos')).toHaveTextContent('84%')
    expect(kpi(bs, 'Aciertos')).toHaveTextContent('42 de 50 manos')
  })

  it('cada ejercicio tiene su gráfica con las últimas tandas, de la más antigua a la más reciente', async () => {
    await openProgress()
    const rc = await section('Running Count')
    const tc = await section('True Count')
    const bs = await section('Estrategia básica')

    expect(chart(rc)).toHaveAccessibleName('Aciertos en tus últimas tandas: de 90% a 67%')
    expect(points(rc)).toEqual(['25 nov · Lenta · 90% (9 de 10)', '26 nov · Media · 67% (4 de 6)'])

    expect(chart(tc)).toHaveAccessibleName('Tiempo medio en tus últimas tandas: de 4,1 s a 2,3 s')
    expect(points(tc)).toEqual(['25 nov · 4,1 s (5 intentos)', '26 nov · 3 s (4 intentos)', '27 nov · 2,3 s (3 intentos)'])

    expect(chart(bs)).toHaveAccessibleName('Aciertos en tus últimas tandas: de 75% a 90%')
    expect(points(bs)).toEqual(['26 nov · 75% (15 de 20)', '27 nov · 90% (27 de 30)'])
  })

  it('con una sola tanda, la gráfica tiene un punto', async () => {
    const data = emptyProgress()
    data.basic_strategy = { ...progress.basic_strategy, recent_sessions: [progress.basic_strategy.recent_sessions[1]] }
    await openProgress(data)
    const bs = await section('Estrategia básica')

    expect(chart(bs)).toHaveAccessibleName('Aciertos en tu última tanda: 90%')
    expect(points(bs)).toEqual(['27 nov · 90% (27 de 30)'])
  })

  it('sin datos, cada ejercicio invita a entrenar y no hay gráficas ni números vacíos', async () => {
    await openProgress(emptyProgress())

    for (const name of ['Running Count', 'True Count', 'Estrategia básica']) {
      const el = await section(name)
      expect(within(el).getByText('Aún no has hecho este ejercicio.')).toBeInTheDocument()
      expect(within(el).getByRole('link', { name: 'Ir a Entrenar' })).toHaveAttribute('href', '/entrenar')
      expect(within(el).queryByRole('group')).not.toBeInTheDocument()
    }
    expect(screen.queryByRole('img')).not.toBeInTheDocument()
    expect(document.body).not.toHaveTextContent(/NaN|undefined|null/)
  })

  it('los ejercicios sin datos salen vacíos y los demás con sus números', async () => {
    const data = emptyProgress()
    data.true_count = progress.true_count
    await openProgress(data)

    const tc = await section('True Count')
    expect(within(tc).queryByText('Aún no has hecho este ejercicio.')).not.toBeInTheDocument()
    expect(kpi(tc, 'Tiempo medio de respuesta')).toHaveTextContent('3,2 s')
    expect(within(await section('Running Count')).getByText('Aún no has hecho este ejercicio.')).toBeInTheDocument()
    expect(within(await section('Estrategia básica')).getByText('Aún no has hecho este ejercicio.')).toBeInTheDocument()
  })

  it('si la API falla, lo dice', async () => {
    await openProgress({ status: 500, body: { detail: 'Error interno del servidor.' } })

    expect(await screen.findByRole('alert')).toHaveTextContent('Error interno del servidor.')
    expect(screen.queryByRole('region', { name: 'Running Count' })).not.toBeInTheDocument()
  })
})
