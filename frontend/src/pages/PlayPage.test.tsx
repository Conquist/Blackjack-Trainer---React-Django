import { cleanup, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import type { Decision, RoundState } from '../api/types'
import { createFakeBackend, type FakeGame } from '../test/fakeBackend'
import { hand, roundState, settledAfterDouble } from '../test/gameData'
import { renderApp } from '../test/renderApp'

const atTable = (game: FakeGame = {}, balance = '1000.00') =>
  createFakeBackend({ users: [{ username: 'sandro', virtual_balance: balance }], loggedInAs: 'sandro', game })

const dealer = () => screen.getByRole('region', { name: 'Banca' })
const handGroup = (n: number) => screen.getByRole('group', { name: `Mano ${n}` })
const ranks = (el: HTMLElement) => within(el).queryAllByTestId('card-rank').map((r) => r.textContent)
const total = (el: HTMLElement) => within(el).getByLabelText('Total').textContent
const message = () => screen.getByRole('status')
const button = (name: string) => screen.getByRole('button', { name })
const rulesPanel = () => screen.getByRole('region', { name: 'Reglas de la mesa' })
const rule = (name: string) => within(rulesPanel()).getByText(name).nextElementSibling?.textContent

async function openTable(game: FakeGame = {}, balance?: string) {
  const backend = atTable(game, balance)
  renderApp('/jugar')
  await screen.findByRole('region', { name: 'Reglas de la mesa' })
  return backend
}

async function deal(user: ReturnType<typeof userEvent.setup>, ...chips: number[]) {
  for (const c of chips) await user.click(button(`Ficha de ${c}`))
  await user.click(button('Repartir'))
}

describe('Pantalla Jugar (mesa)', () => {
  it('muestra la cabecera de la maqueta y las reglas de la partida', async () => {
    await openTable()

    expect(screen.getByRole('heading', { level: 1, name: 'Mesa' })).toBeInTheDocument()
    expect(screen.getByText(/^Elige tu apuesta y decide\./)).toBeInTheDocument()
    expect(rule('Barajas')).toBe('6')
    expect(rule('Banca con soft 17')).toBe('Se planta (S17)')
    expect(rule('Doblar tras dividir')).toBe('Sí (DAS)')
    expect(rule('Rendición')).toBe('Temprana')
    expect(rule('Pago blackjack')).toBe('3:2')
    expect(rule('Penetración')).toBe('75%')
    expect(screen.getByText('Blackjack paga 3 a 2 · La banca se planta en todos los 17')).toBeInTheDocument()
  })

  it('refleja otras reglas en el panel y en el tapete', async () => {
    await openTable({
      rules: { dealer_hits_soft_17: true, blackjack_payout: '6:5', surrender: 'none', double_after_split: false },
    })

    expect(rule('Banca con soft 17')).toBe('Pide (H17)')
    expect(rule('Doblar tras dividir')).toBe('No')
    expect(rule('Rendición')).toBe('No')
    expect(rule('Pago blackjack')).toBe('6:5')
    expect(screen.getByText('Blackjack paga 6 a 5 · La banca pide con 17 blando')).toBeInTheDocument()
  })

  it('sin ronda las acciones están desactivadas y pide una apuesta', async () => {
    await openTable()

    for (const name of ['Pedir', 'Plantarse', 'Doblar', 'Dividir', 'Rendirse']) {
      expect(button(name)).toBeDisabled()
    }
    expect(button('Repartir')).toBeDisabled()
    expect(message()).toHaveTextContent('Elige tu apuesta con las fichas y pulsa Repartir.')
  })

  it('las fichas suman la apuesta y Borrar apuesta la pone a cero', async () => {
    const user = userEvent.setup()
    await openTable()

    await user.click(button('Ficha de 25'))
    await user.click(button('Ficha de 5'))
    await user.click(button('Ficha de 25'))
    expect(screen.getByLabelText('Apuesta')).toHaveTextContent('55')
    expect(button('Repartir')).toBeEnabled()

    await user.click(button('Borrar apuesta'))
    expect(screen.getByLabelText('Apuesta')).toHaveTextContent('0')
    expect(button('Repartir')).toBeDisabled()
  })

  it('repartir envía la apuesta y pinta la ronda con la carta oculta', async () => {
    const user = userEvent.setup()
    const backend = await openTable({ deal: () => roundState() })

    await deal(user, 25)

    expect(await screen.findByText('11 duro contra un 6. Elige una acción.')).toBeInTheDocument()
    expect(backend.requestsTo('/api/game/sessions/1/rounds/')[0].body).toEqual({ bet: 25 })
    expect(ranks(dealer())).toEqual(['6'])
    expect(within(dealer()).getByRole('img', { name: 'Carta oculta' })).toBeInTheDocument()
    expect(total(dealer())).toBe('6')
    expect(ranks(handGroup(1))).toEqual(['6', '5'])
    expect(total(handGroup(1))).toBe('11')
    expect(screen.getByText('975,00')).toBeInTheDocument()
  })

  it('los botones siguen las acciones legales y no se reparte a mitad de ronda', async () => {
    const user = userEvent.setup()
    await openTable({ deal: () => roundState() })
    await deal(user, 25)
    await screen.findByText(/Elige una acción/)

    for (const name of ['Pedir', 'Plantarse', 'Doblar', 'Rendirse']) expect(button(name)).toBeEnabled()
    expect(button('Dividir')).toBeDisabled()
    expect(button('Repartir')).toBeDisabled()
  })

  it('una acción se envía y al liquidar se ve el resultado y el saldo nuevo', async () => {
    const user = userEvent.setup()
    const backend = await openTable({ deal: () => roundState(), act: () => settledAfterDouble() })
    await deal(user, 25)
    await screen.findByText(/Elige una acción/)

    await user.click(button('Doblar'))

    expect(await screen.findByText('Ganas 50 fichas.')).toBeInTheDocument()
    expect(backend.requestsTo('/api/game/rounds/7/actions/')[0].body).toEqual({ action: 'double' })
    expect(ranks(dealer())).toEqual(['6', '10', '9'])
    expect(within(dealer()).queryByRole('img', { name: 'Carta oculta' })).not.toBeInTheDocument()
    expect(total(handGroup(1))).toBe('21')
    expect(screen.getByText('1.050,00')).toBeInTheDocument()
    expect(button('Pedir')).toBeDisabled()
    expect(button('Repartir')).toBeEnabled() // se mantiene la apuesta anterior
    expect(screen.getByLabelText('Apuesta')).toHaveTextContent('25')
  })

  it.each([
    ['-25.00', 'lose', 'Pierdes 25 fichas.'],
    ['0.00', 'push', 'Empate: recuperas tu apuesta.'],
  ] as const)('resultado neto %s', async (net, outcome, text) => {
    const user = userEvent.setup()
    await openTable({
      deal: () => roundState(),
      act: () => settledAfterDouble({ net_result: net, hands: [hand({ outcome, payout: '0.00' })] }),
    })
    await deal(user, 25)
    await screen.findByText(/Elige una acción/)
    await user.click(button('Plantarse'))

    expect(await screen.findByText(text)).toBeInTheDocument()
  })

  it('el blackjack tiene su propio mensaje', async () => {
    const user = userEvent.setup()
    await openTable({
      deal: () =>
        settledAfterDouble({
          dealer: { cards: ['9D', '7C'], total: 16 },
          hands: [hand({ cards: ['AS', 'KH'], total: 21, soft: true, outcome: 'blackjack', payout: '62.50' })],
          net_result: '37.50',
          balance: '1037.50',
        }),
    })
    await deal(user, 25)

    expect(await screen.findByText('¡Blackjack! Ganas 37,50 fichas.')).toBeInTheDocument()
  })

  it('con un As de la banca ofrece el seguro', async () => {
    const user = userEvent.setup()
    const backend = await openTable({
      deal: () =>
        roundState({
          phase: 'insurance',
          dealer: { cards: ['AS', null], total: 11 },
          hands: [hand({ cards: ['10S', '9H'], total: 19 })],
          legal_actions: ['insurance', 'no_insurance'],
        }),
      act: () => roundState({ dealer: { cards: ['AS', null], total: 11 }, legal_actions: ['hit', 'stand'] }),
    })
    await deal(user, 25)

    expect(await screen.findByText('La banca muestra un As. ¿Quieres seguro?')).toBeInTheDocument()
    expect(button('Tomar seguro')).toBeEnabled()
    expect(button('Pedir')).toBeDisabled()

    await user.click(button('Sin seguro'))
    await waitFor(() => expect(button('Pedir')).toBeEnabled())
    expect(backend.requestsTo('/api/game/rounds/7/actions/')[0].body).toEqual({ action: 'no_insurance' })
    expect(screen.queryByRole('button', { name: 'Tomar seguro' })).not.toBeInTheDocument()
  })

  it('tras dividir pinta una mano por apuesta y marca la que se juega', async () => {
    const user = userEvent.setup()
    await openTable({
      deal: () => roundState({ hands: [hand({ cards: ['8S', '8H'], total: 16 })], legal_actions: ['hit', 'stand', 'double', 'split'] }),
      act: () =>
        roundState({
          hands: [hand({ cards: ['8S', '3C'], total: 11 }), hand({ cards: ['8H', '10D'], total: 18 })],
          active_hand: 1,
          legal_actions: ['hit', 'stand'],
          balance: '950.00',
        }),
    })
    await deal(user, 25)
    await screen.findByText(/Elige una acción/)
    expect(button('Dividir')).toBeEnabled()

    await user.click(button('Dividir'))

    expect(await screen.findByText('Mano 2: 18 duro contra un 6. Elige una acción.')).toBeInTheDocument()
    expect(ranks(handGroup(1))).toEqual(['8', '3'])
    expect(ranks(handGroup(2))).toEqual(['8', '10'])
    expect(handGroup(2)).toHaveAttribute('aria-current', 'true')
    expect(handGroup(1)).not.toHaveAttribute('aria-current')
  })

  it('no deja repartir por debajo de la apuesta mínima y lo explica', async () => {
    const user = userEvent.setup()
    await openTable()

    await user.click(button('Ficha de 5'))
    expect(button('Repartir')).toBeDisabled()
    expect(screen.getByText('La apuesta mínima es de 10 fichas.')).toBeInTheDocument()

    await user.click(button('Ficha de 5'))
    expect(button('Repartir')).toBeEnabled()
    expect(screen.queryByText('La apuesta mínima es de 10 fichas.')).not.toBeInTheDocument()
  })

  it('muestra los errores por campo de la API', async () => {
    const user = userEvent.setup()
    await openTable({
      deal: () => ({ status: 400, body: { bet: ['Asegúrese de que este valor es menor o igual a 500.'] } }),
    })

    await deal(user, 100)

    expect(await screen.findByRole('alert')).toHaveTextContent('Asegúrese de que este valor es menor o igual a 500.')
  })

  it('muestra los errores de la API al repartir', async () => {
    const user = userEvent.setup()
    await openTable({ deal: () => ({ status: 400, body: { detail: 'No tienes saldo suficiente.' } }) })

    await deal(user, 100)

    expect(await screen.findByRole('alert')).toHaveTextContent('No tienes saldo suficiente.')
  })

  it('recupera la ronda en juego al entrar en la mesa', async () => {
    await openTable({ round: roundState() })

    expect(await screen.findByText('11 duro contra un 6. Elige una acción.')).toBeInTheDocument()
    expect(ranks(handGroup(1))).toEqual(['6', '5'])
    expect(button('Pedir')).toBeEnabled()
  })

  it('cambiar reglas crea una partida nueva con las reglas elegidas', async () => {
    const user = userEvent.setup()
    const backend = await openTable()

    await user.click(button('Cambiar reglas'))
    await user.selectOptions(screen.getByLabelText('Barajas'), '2')
    await user.selectOptions(screen.getByLabelText('Pago del blackjack'), '6:5')
    await user.selectOptions(screen.getByLabelText('La banca con soft 17'), 'Pide (H17)')
    await user.selectOptions(screen.getByLabelText('Rendición'), 'Sin rendición')
    await user.click(button('Guardar reglas'))

    await waitFor(() => expect(rule('Barajas')).toBe('2'))
    expect(backend.requestsTo('/api/game/sessions/')[0].body).toMatchObject({
      decks: 2,
      blackjack_payout: '6:5',
      dealer_hits_soft_17: true,
      surrender: 'none',
      double_after_split: true,
    })
    expect(rule('Pago blackjack')).toBe('6:5')
    expect(rule('Rendición')).toBe('No')
    expect(screen.getByText('Blackjack paga 6 a 5 · La banca pide con 17 blando')).toBeInTheDocument()
  })

  it('el selector de reglas ofrece los tres modos de rendición', async () => {
    const user = userEvent.setup()
    const backend = await openTable()

    await user.click(button('Cambiar reglas'))
    const select = screen.getByLabelText('Rendición')
    expect(select).toHaveDisplayValue('Rendición temprana')
    expect(within(select).getAllByRole('option').map((o) => o.textContent)).toEqual([
      'Sin rendición',
      'Rendición temprana',
      'Rendición tardía',
    ])
    await user.selectOptions(select, 'Rendición tardía')
    await user.click(button('Guardar reglas'))

    await waitFor(() => expect(rule('Rendición')).toBe('Tardía'))
    expect(backend.requestsTo('/api/game/sessions/')[0].body).toMatchObject({ surrender: 'late' })
  })

  it('el selector parte del modo guardado en la partida', async () => {
    const user = userEvent.setup()
    await openTable({ rules: { surrender: 'late' } })

    expect(rule('Rendición')).toBe('Tardía')
    await user.click(button('Cambiar reglas'))
    expect(screen.getByLabelText('Rendición')).toHaveDisplayValue('Rendición tardía')
  })

  it('sin rendición el botón Rendirse no aparece', async () => {
    const user = userEvent.setup()
    await openTable({ rules: { surrender: 'none' }, deal: () => roundState({ legal_actions: ['hit', 'stand', 'double'] }) })

    expect(screen.queryByRole('button', { name: 'Rendirse' })).not.toBeInTheDocument()
    await deal(user, 25)
    await screen.findByText(/Elige una acción/)
    expect(screen.queryByRole('button', { name: 'Rendirse' })).not.toBeInTheDocument()
    for (const name of ['Pedir', 'Plantarse', 'Doblar']) expect(button(name)).toBeEnabled()
  })

  it('con rendición tardía el botón Rendirse sí aparece', async () => {
    const user = userEvent.setup()
    await openTable({ rules: { surrender: 'late' }, deal: () => roundState() })

    await deal(user, 25)
    await screen.findByText(/Elige una acción/)
    expect(button('Rendirse')).toBeEnabled()
  })

  it('no deja cambiar las reglas a mitad de ronda', async () => {
    await openTable({ round: roundState() })
    await screen.findByText(/Elige una acción/)

    expect(button('Cambiar reglas')).toBeDisabled()
  })

})

describe('Ayudas de la mesa', () => {
  const helps = () => screen.getByRole('region', { name: 'Ayudas' })
  const correction = () => within(helps()).getByRole('checkbox', { name: 'Corregir con estrategia básica' })
  const countToggle = () => within(helps()).getByRole('checkbox', { name: 'Mostrar conteo Hi-Lo' })
  const hud = () => screen.queryByLabelText('Conteo Hi-Lo')

  const decision = (overrides: Partial<Decision> = {}): Decision => ({
    action: 'double',
    correct_action: 'double',
    is_correct: true,
    player_total: 11,
    soft: false,
    pair: false,
    dealer_upcard: 6,
    ...overrides,
  })

  /** Reparte la ronda de la maqueta (11 contra 6); a la siguiente acción el backend responde con `reply`. */
  async function playOnce(reply: RoundState, game: FakeGame = {}) {
    const user = userEvent.setup()
    await openTable({ deal: () => roundState(), act: () => reply, ...game })
    await deal(user, 25)
    await screen.findByText(/Elige una acción/)
    return user
  }

  it('hay dos ayudas: la corrección activada y el conteo desactivado; ya no está la ventaja de la casa', async () => {
    await openTable()

    expect(correction()).toBeEnabled()
    expect(correction()).toBeChecked()
    expect(countToggle()).toBeEnabled()
    expect(countToggle()).not.toBeChecked()
    expect(within(helps()).getAllByRole('checkbox')).toHaveLength(2)
    expect(screen.queryByText(/ventaja de la casa/i)).not.toBeInTheDocument()
    expect(screen.queryByText('Próximamente')).not.toBeInTheDocument()
  })

  it('una jugada correcta se marca y se ve también el resultado', async () => {
    const user = await playOnce(settledAfterDouble({ decision: decision() }))
    await user.click(button('Doblar'))

    expect(await screen.findByText('✓ Correcto: con 11 duro contra un 6, la estrategia básica dice doblar.')).toBeInTheDocument()
    expect(screen.getByText('Ganas 50 fichas.')).toBeInTheDocument()
  })

  it('una jugada incorrecta dice qué tocaba', async () => {
    const user = await playOnce(
      roundState({
        hands: [hand({ cards: ['6C', '5H', '2D'], total: 13 })],
        legal_actions: ['hit', 'stand'],
        decision: decision({ action: 'hit', is_correct: false }),
      }),
    )
    await user.click(button('Pedir'))

    expect(
      await screen.findByText('✗ Con 11 duro contra un 6, la estrategia básica dice doblar. Has elegido pedir.'),
    ).toBeInTheDocument()
    expect(message()).toHaveTextContent('13 duro contra un 6. Elige una acción.')
  })

  it.each([
    [{ player_total: 18, soft: true, dealer_upcard: 3 }, 'con 18 blando contra un 3'],
    [{ player_total: 16, pair: true, dealer_upcard: 11 }, 'con una pareja de 8 contra un As'],
    [{ player_total: 12, soft: true, pair: true, dealer_upcard: 10 }, 'con una pareja de ases contra un 10'],
    [{ player_total: 20, pair: true, dealer_upcard: 2 }, 'con una pareja de 10 contra un 2'],
  ])('describe la mano: %o', async (situation, text) => {
    const user = await playOnce(settledAfterDouble({ decision: decision(situation) }))
    await user.click(button('Doblar'))

    expect(await screen.findByText(new RegExp(text))).toBeInTheDocument()
  })

  it.each([
    ['surrender', 'rendirse'],
    ['split', 'dividir'],
    ['stand', 'plantarse'],
    ['hit', 'pedir'],
  ] as const)('nombra la jugada correcta %s', async (correct, name) => {
    const user = await playOnce(settledAfterDouble({ decision: decision({ is_correct: false, correct_action: correct }) }))
    await user.click(button('Doblar'))

    expect(await screen.findByText(new RegExp(`dice ${name}\\. Has elegido doblar\\.`))).toBeInTheDocument()
  })

  it('el seguro: la estrategia básica no lo toma nunca', async () => {
    const user = userEvent.setup()
    const insurance = roundState({ phase: 'insurance', dealer: { cards: ['AD', null], total: 11 }, legal_actions: ['insurance', 'no_insurance'] })
    let reply = settledAfterDouble({
      decision: decision({ action: 'insurance', correct_action: 'no_insurance', is_correct: false, dealer_upcard: 11 }),
    })
    await openTable({ deal: () => insurance, act: () => reply })
    await deal(user, 25)
    await user.click(await screen.findByRole('button', { name: 'Tomar seguro' }))
    expect(
      await screen.findByText('✗ La estrategia básica dice no tomar nunca el seguro. Has elegido tomarlo.'),
    ).toBeInTheDocument()

    reply = settledAfterDouble({
      decision: decision({ action: 'no_insurance', correct_action: 'no_insurance', is_correct: true, dealer_upcard: 11 }),
    })
    await deal(user)
    await user.click(await screen.findByRole('button', { name: 'Sin seguro' }))
    expect(await screen.findByText('✓ Correcto: la estrategia básica dice no tomar nunca el seguro.')).toBeInTheDocument()
  })

  it('sin la corrección solo dice qué has elegido', async () => {
    const user = await playOnce(settledAfterDouble({ decision: decision({ action: 'hit', is_correct: false }) }))
    await user.click(correction())
    await user.click(button('Doblar'))

    expect(await screen.findByText('Has elegido pedir.')).toBeInTheDocument()
    expect(screen.queryByText(/estrategia básica dice/)).not.toBeInTheDocument()
    expect(screen.getByText('Ganas 50 fichas.')).toBeInTheDocument()
  })

  it('al repartir no hay corrección de la ronda anterior', async () => {
    const user = await playOnce(settledAfterDouble({ decision: decision() }))
    await user.click(button('Doblar'))
    await screen.findByText(/✓ Correcto/)

    await user.click(button('Repartir'))
    await screen.findByText('11 duro contra un 6. Elige una acción.')
    expect(screen.queryByText(/✓ Correcto/)).not.toBeInTheDocument()
  })

  it('el conteo está oculto hasta activarlo y sigue a la ronda', async () => {
    const user = await playOnce(settledAfterDouble({ count: { running: -2, true: -0.4, decks_remaining: 5.8 } }), {
      count: { running: 3, true: 0.6, decks_remaining: 5 },
    })
    expect(hud()).not.toBeInTheDocument()

    await user.click(countToggle())
    expect(hud()).toHaveTextContent('RC 0')
    expect(hud()).toHaveTextContent('TC 0,0')

    await user.click(button('Doblar'))
    await waitFor(() => expect(hud()).toHaveTextContent('RC -2'))
    expect(hud()).toHaveTextContent('TC -0,4')

    await user.click(countToggle())
    expect(hud()).not.toBeInTheDocument()
  })

  it('las ayudas se recuerdan al salir y volver a la mesa', async () => {
    const user = userEvent.setup()
    await openTable()
    await user.click(countToggle())
    await user.click(correction())
    cleanup()

    await openTable()
    expect(countToggle()).toBeChecked()
    expect(correction()).not.toBeChecked()
    expect(hud()).toBeInTheDocument()
  })

  it.each(['{roto', '"texto"', '{"correction": "sí", "count": 1}'])(
    'con ayudas guardadas no válidas (%s) se usan las de por defecto',
    async (stored) => {
      localStorage.setItem('bjt.helps', stored)
      await openTable()

      expect(correction()).toBeChecked()
      expect(countToggle()).not.toBeChecked()
    },
  )

  it('el conteo de la partida se ve antes de la primera ronda', async () => {
    const user = userEvent.setup()
    await openTable({ count: { running: 3, true: 0.6, decks_remaining: 5 } })

    await user.click(countToggle())
    expect(hud()).toHaveTextContent('RC +3')
    expect(hud()).toHaveTextContent('TC +0,6')
  })
})
