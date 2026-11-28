import { act, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createFakeBackend, type FakeAttemptBody, type FakeGrade, type FakeTraining } from '../test/fakeBackend'
import { renderApp } from '../test/renderApp'

// Los ejercicios son aleatorios: cada test decide cuáles salen. Si no quedan, salen los de verdad.
const next = vi.hoisted(() => ({
  cards: [] as string[][],
  trueCount: [] as { running_count: number; decks_remaining: number }[],
  strategy: [] as { cards: string[]; dealer_upcard: string }[],
}))

vi.mock('../components/train/generators', async (importOriginal) => {
  const real = await importOriginal<typeof import('../components/train/generators')>()
  return {
    ...real,
    runningCountCards: (n: number) => next.cards.shift() ?? real.runningCountCards(n),
    trueCountPrompt: (decks: number) => next.trueCount.shift() ?? real.trueCountPrompt(decks),
    strategyPrompt: () => next.strategy.shift() ?? real.strategyPrompt(),
  }
})

// Running Count +1 (K −1, 4 +1, 7 0, 2 +1, A −1, 5 +1, 10 −1, 3 +1, Q −1, 9 0, 6 +1, 8 0).
const TWELVE = ['KS', '4H', '7D', '2C', 'AS', '5H', '10D', '3S', 'QC', '9H', '6C', '8D']
const EIGHT = ['KS', '4H', '7D', '2C', 'AS', '5H', '10D', '3S'] // +1
const LOW_EIGHT = ['2S', '3H', '4D', '5C', '6S', '7H', '8D', '9C'] // +5
const TWENTY = [...TWELVE, ...EIGHT]

beforeEach(() => {
  vi.useFakeTimers({ shouldAdvanceTime: true })
  next.cards = []
  next.trueCount = []
  next.strategy = []
})

afterEach(() => {
  vi.useRealTimers()
})

async function openTrain(training: FakeTraining = {}) {
  const backend = createFakeBackend({ users: [{ username: 'sandro' }], loggedInAs: 'sandro', training })
  renderApp('/entrenar')
  await screen.findByRole('heading', { level: 1, name: 'Ejercicios' })
  return backend
}

/** Correcciones guionizadas, una por intento. */
const grades =
  (...list: FakeGrade[]) =>
  () =>
    list.shift()!

const setupUser = () => userEvent.setup({ advanceTimers: vi.advanceTimersByTime })
const wait = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms))
const mode = (name: string) => screen.getByRole('button', { name: new RegExp(`^${name}`) })
const stage = () => screen.getByRole('region', { name: 'Ejercicio' })
const button = (name: string) => screen.getByRole('button', { name })
const ranks = (el: HTMLElement) => within(el).queryAllByTestId('card-rank').map((r) => r.textContent)
const stat = (label: string) => within(stage()).getByText(label).nextElementSibling?.textContent
const actions = () =>
  within(within(stage()).getByRole('group', { name: 'Jugadas' }))
    .getAllByRole('button')
    .map((b) => b.textContent)
const attempts = (backend: ReturnType<typeof createFakeBackend>, session = 1) =>
  backend.requestsTo(`/api/training/sessions/${session}/attempts/`).map((r) => r.body as FakeAttemptBody)
const sessions = (backend: ReturnType<typeof createFakeBackend>) =>
  backend.requestsTo('/api/training/sessions/').map((r) => r.body)

describe('Pantalla Entrenar', () => {
  it('muestra los tres ejercicios en una fila, los ajustes y el paso del RC al True Count', async () => {
    await openTrain()

    expect(screen.getByText(/^Elige un ejercicio/)).toBeInTheDocument()
    const modes = within(screen.getByRole('group', { name: 'Ejercicios' })).getAllByRole('button')
    expect(modes).toHaveLength(3)
    expect(modes[0]).toHaveAccessibleName(/^Running Count/)
    expect(modes[1]).toHaveAccessibleName(/^True Count/)
    expect(modes[2]).toHaveAccessibleName(/^Estrategia básica/)
    expect(mode('Running Count')).toHaveAttribute('aria-pressed', 'true')
    expect(mode('True Count')).toHaveAttribute('aria-pressed', 'false')
    expect(within(mode('Running Count')).getByText('Hi-Lo')).toBeInTheDocument()
    expect(within(mode('True Count')).getByText('Conversión')).toBeInTheDocument()

    const settings = screen.getByRole('region', { name: 'Ajustes' })
    expect(within(settings).getByLabelText('Velocidad')).toHaveDisplayValue('Media · 1,2 s')
    expect(within(settings).getByLabelText('Cartas')).toHaveDisplayValue('12')
    expect(within(stage()).getByText('Pulsa empezar · 12 cartas')).toBeInTheDocument()
    expect(button('Empezar')).toBeInTheDocument()

    const tc = screen.getByRole('region', { name: 'Del RC al True Count' })
    expect(within(tc).getByText('+6').nextElementSibling).toHaveTextContent('Running Count')
    expect(within(tc).getByText('3').nextElementSibling).toHaveTextContent('Barajas restantes')
    expect(within(tc).getByText('+2').nextElementSibling).toHaveTextContent('True Count')
    expect(within(tc).getByText('Con TC +2 o más, la ventaja pasa al jugador y se sube la apuesta.')).toBeInTheDocument()
  })

  describe('Running Count', () => {
    it('enseña las cartas una a una a la velocidad elegida y corrige el conteo final', async () => {
      next.cards.push(TWELVE)
      const backend = await openTrain({ grade: grades({ expected_answer: '1', is_correct: true }) })
      const user = setupUser()

      await user.click(button('Empezar'))
      for (let i = 0; i < 12; i++) {
        expect(within(stage()).getByText(`Carta ${i + 1} de 12`)).toBeInTheDocument()
        expect(ranks(stage())).toEqual([TWELVE[i].slice(0, -1)])
        await wait(1200)
      }
      expect(within(stage()).getByText('¿Cuál es el Running Count?')).toBeInTheDocument()
      expect(ranks(stage())).toEqual([])

      await wait(2000)
      await user.type(screen.getByRole('textbox', { name: 'Tu Running Count' }), '+1{Enter}')
      expect(await within(stage()).findByText('✓ Correcto: +1')).toBeInTheDocument()

      expect(sessions(backend)).toEqual([{ mode: 'running_count', settings: { cards: 12, speed_ms: 1200 } }])
      const [sent] = attempts(backend)
      expect(sent.prompt).toEqual({ cards: TWELVE })
      expect(sent.answer).toBe('+1')
      expect(sent.response_ms).toBeGreaterThanOrEqual(2000)
      expect(sent.response_ms).toBeLessThan(4000)
    })

    it('si fallas, enseña el conteo y la secuencia; otra ronda sigue en la misma sesión', async () => {
      next.cards.push(EIGHT, LOW_EIGHT)
      const backend = await openTrain({
        grade: grades({ expected_answer: '1', is_correct: false }, { expected_answer: '5', is_correct: true }),
      })
      const user = setupUser()

      await user.selectOptions(screen.getByLabelText('Cartas'), '8')
      expect(within(stage()).getByText('Pulsa empezar · 8 cartas')).toBeInTheDocument()
      await user.click(button('Empezar'))
      await wait(8 * 1200)
      await user.type(screen.getByRole('textbox', { name: 'Tu Running Count' }), '3{Enter}')
      expect(await within(stage()).findByText('✗ Era +1. Secuencia: K 4 7 2 A 5 10 3')).toBeInTheDocument()
      expect(within(stage()).getByText('Esta sesión: 0 de 1 aciertos')).toBeInTheDocument()

      await user.click(button('Otra ronda'))
      expect(ranks(stage())).toEqual(['2'])
      await wait(8 * 1200)
      await user.type(screen.getByRole('textbox', { name: 'Tu Running Count' }), '5')
      await user.click(button('Comprobar'))
      expect(await within(stage()).findByText('✓ Correcto: +5')).toBeInTheDocument()
      expect(within(stage()).getByText('Esta sesión: 1 de 2 aciertos')).toBeInTheDocument()

      expect(sessions(backend)).toHaveLength(1)
      expect(attempts(backend).map((a) => a.prompt)).toEqual([{ cards: EIGHT }, { cards: LOW_EIGHT }])
    })

    it('los ajustes cambian el ritmo y el número de cartas, y empiezan otra sesión', async () => {
      next.cards.push(EIGHT, TWENTY)
      const backend = await openTrain()
      const user = setupUser()

      await user.selectOptions(screen.getByLabelText('Cartas'), '8')
      await user.selectOptions(screen.getByLabelText('Velocidad'), 'Rápida · 0,7 s')
      await user.click(button('Empezar'))
      expect(within(stage()).getByText('Carta 1 de 8')).toBeInTheDocument()
      await wait(700)
      expect(within(stage()).getByText('Carta 2 de 8')).toBeInTheDocument()
      await wait(7 * 700)
      await user.type(screen.getByRole('textbox', { name: 'Tu Running Count' }), '1{Enter}')
      await within(stage()).findByText('✓ Correcto: +1')

      await user.selectOptions(screen.getByLabelText('Cartas'), '20')
      expect(within(stage()).getByText('Pulsa empezar · 20 cartas')).toBeInTheDocument()
      await user.click(button('Empezar'))
      await wait(20 * 700)
      await user.type(screen.getByRole('textbox', { name: 'Tu Running Count' }), '1{Enter}')
      await within(stage()).findByText('✓ Correcto: +1')

      expect(sessions(backend)).toEqual([
        { mode: 'running_count', settings: { cards: 8, speed_ms: 700 } },
        { mode: 'running_count', settings: { cards: 20, speed_ms: 700 } },
      ])
      expect(attempts(backend, 2).map((a) => a.prompt)).toEqual([{ cards: TWENTY }])
    })

    it('no envía respuestas que no son un número entero', async () => {
      next.cards.push(EIGHT)
      const backend = await openTrain()
      const user = setupUser()

      await user.selectOptions(screen.getByLabelText('Cartas'), '8')
      await user.click(button('Empezar'))
      await wait(8 * 1200)
      await user.type(screen.getByRole('textbox', { name: 'Tu Running Count' }), 'dos{Enter}')

      expect(await within(stage()).findByRole('alert')).toHaveTextContent('Escribe un número entero.')
      expect(attempts(backend)).toEqual([])
    })

    it('si la API rechaza el intento, enseña el motivo', async () => {
      next.cards.push(EIGHT)
      await openTrain({ grade: grades({ status: 409, body: { detail: 'Esta sesión ya ha terminado: empieza otra.' } }) })
      const user = setupUser()

      await user.selectOptions(screen.getByLabelText('Cartas'), '8')
      await user.click(button('Empezar'))
      await wait(8 * 1200)
      await user.type(screen.getByRole('textbox', { name: 'Tu Running Count' }), '1{Enter}')

      expect(await within(stage()).findByRole('alert')).toHaveTextContent('Esta sesión ya ha terminado: empieza otra.')
    })
  })

  it('True Count: enseña el RC y las barajas que quedan y corrige el redondeo', async () => {
    next.trueCount.push({ running_count: 7, decks_remaining: 2.5 }, { running_count: -5, decks_remaining: 2 })
    const backend = await openTrain({
      grade: grades({ expected_answer: '3', is_correct: false }, { expected_answer: '-3', is_correct: true }),
    })
    const user = setupUser()

    await user.click(mode('True Count'))
    expect(mode('True Count')).toHaveAttribute('aria-pressed', 'true')
    expect(mode('Running Count')).toHaveAttribute('aria-pressed', 'false')
    expect(screen.getByLabelText('Barajas del zapato')).toHaveDisplayValue('6 barajas')
    expect(screen.queryByLabelText('Velocidad')).not.toBeInTheDocument()

    await user.click(button('Empezar'))
    expect(stat('Running Count')).toBe('+7')
    expect(stat('Barajas restantes')).toBe('2,5')
    await wait(1000)
    await user.type(screen.getByRole('textbox', { name: 'Tu True Count' }), '2{Enter}')
    expect(await within(stage()).findByText('✗ Era +3 (+7 ÷ 2,5 = 2,8)')).toBeInTheDocument()

    await user.click(button('Siguiente'))
    expect(stat('Running Count')).toBe('-5')
    expect(stat('Barajas restantes')).toBe('2')
    await user.type(screen.getByRole('textbox', { name: 'Tu True Count' }), '-3{Enter}')
    expect(await within(stage()).findByText('✓ Correcto: -3 (-5 ÷ 2 = -2,5)')).toBeInTheDocument()

    expect(sessions(backend)).toEqual([{ mode: 'true_count', settings: { decks: 6 } }])
    const sent = attempts(backend)
    expect(sent.map((a) => [a.prompt, a.answer])).toEqual([
      [{ running_count: 7, decks_remaining: 2.5 }, '2'],
      [{ running_count: -5, decks_remaining: 2 }, '-3'],
    ])
    expect(sent[0].response_ms).toBeGreaterThanOrEqual(1000)
  })

  describe('Estrategia básica', () => {
    it('enseña la mano y la carta de la banca y corrige la jugada con las reglas de la mesa', async () => {
      next.strategy.push({ cards: ['10C', '6D'], dealer_upcard: 'KS' })
      const backend = await openTrain({ grade: grades({ expected_answer: 'surrender', is_correct: false }) })
      const user = setupUser()

      await user.click(mode('Estrategia básica'))
      expect(screen.getByLabelText('Barajas')).toHaveDisplayValue('6')
      expect(screen.getByLabelText('Banca con soft 17')).toHaveDisplayValue('Se planta (S17)')
      expect(screen.getByLabelText('Doblar tras dividir')).toHaveDisplayValue('Sí (DAS)')
      expect(screen.getByLabelText('Rendición')).toHaveDisplayValue('Temprana')

      await user.click(button('Empezar'))
      expect(ranks(within(stage()).getByRole('group', { name: 'Banca' }))).toEqual(['K'])
      expect(ranks(within(stage()).getByRole('group', { name: 'Tu mano' }))).toEqual(['10', '6'])
      expect(actions()).toEqual(['Pedir', 'Plantarse', 'Doblar', 'Rendirse'])

      await wait(1200)
      await user.click(button('Plantarse'))
      expect(
        await within(stage()).findByText(
          '✗ Con 16 duro contra un 10, la estrategia básica dice rendirse. Has elegido plantarse.',
        ),
      ).toBeInTheDocument()
      expect(button('Siguiente')).toBeInTheDocument()

      expect(sessions(backend)).toEqual([
        {
          mode: 'basic_strategy',
          settings: { decks: 6, dealer_hits_soft_17: false, double_after_split: true, surrender: 'early' },
        },
      ])
      const [sent] = attempts(backend)
      expect(sent.prompt).toEqual({ cards: ['10C', '6D'], dealer_upcard: 'KS' })
      expect(sent.answer).toBe('stand')
      expect(sent.response_ms).toBeGreaterThanOrEqual(1200)
    })

    it('las jugadas dependen de la mano y de las reglas elegidas', async () => {
      next.strategy.push({ cards: ['8C', '8D'], dealer_upcard: '6S' }, { cards: ['AC', '7D'], dealer_upcard: '9S' })
      const backend = await openTrain({
        grade: grades({ expected_answer: 'split', is_correct: true }, { expected_answer: 'hit', is_correct: false }),
      })
      const user = setupUser()

      await user.click(mode('Estrategia básica'))
      await user.selectOptions(screen.getByLabelText('Barajas'), '1')
      await user.selectOptions(screen.getByLabelText('Banca con soft 17'), 'Pide (H17)')
      await user.selectOptions(screen.getByLabelText('Doblar tras dividir'), 'No')
      await user.selectOptions(screen.getByLabelText('Rendición'), 'No')

      await user.click(button('Empezar'))
      expect(actions()).toEqual(['Pedir', 'Plantarse', 'Doblar', 'Dividir'])
      await user.click(button('Dividir'))
      expect(
        await within(stage()).findByText('✓ Correcto: con una pareja de 8 contra un 6, la estrategia básica dice dividir.'),
      ).toBeInTheDocument()

      await user.click(button('Siguiente'))
      expect(actions()).toEqual(['Pedir', 'Plantarse', 'Doblar'])
      await user.click(button('Plantarse'))
      expect(
        await within(stage()).findByText(
          '✗ Con 18 blando contra un 9, la estrategia básica dice pedir. Has elegido plantarse.',
        ),
      ).toBeInTheDocument()

      expect(sessions(backend)).toEqual([
        {
          mode: 'basic_strategy',
          settings: { decks: 1, dealer_hits_soft_17: true, double_after_split: false, surrender: 'none' },
        },
      ])
      expect(attempts(backend).map((a) => a.answer)).toEqual(['split', 'stand'])
    })

    it('con rendición tardía se puede rendir y la tanda guarda el modo', async () => {
      next.strategy.push({ cards: ['10C', '4D'], dealer_upcard: 'KS' })
      const backend = await openTrain({ grade: grades({ expected_answer: 'hit', is_correct: false }) })
      const user = setupUser()

      await user.click(mode('Estrategia básica'))
      const select = screen.getByLabelText('Rendición')
      expect(within(select).getAllByRole('option').map((o) => o.textContent)).toEqual(['No', 'Temprana', 'Tardía'])
      await user.selectOptions(select, 'Tardía')

      await user.click(button('Empezar'))
      expect(actions()).toEqual(['Pedir', 'Plantarse', 'Doblar', 'Rendirse'])
      await user.click(button('Rendirse'))
      expect(
        await within(stage()).findByText('✗ Con 14 duro contra un 10, la estrategia básica dice pedir. Has elegido rendirse.'),
      ).toBeInTheDocument()

      expect(sessions(backend)).toEqual([
        {
          mode: 'basic_strategy',
          settings: { decks: 6, dealer_hits_soft_17: false, double_after_split: true, surrender: 'late' },
        },
      ])
    })
  })
})
