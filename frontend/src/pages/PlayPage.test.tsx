import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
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
      rules: { dealer_hits_soft_17: true, blackjack_payout: '6:5', surrender: false, double_after_split: false },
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
    await user.click(screen.getByLabelText('Rendición temprana'))
    await user.click(button('Guardar reglas'))

    await waitFor(() => expect(rule('Barajas')).toBe('2'))
    expect(backend.requestsTo('/api/game/sessions/')[0].body).toMatchObject({
      decks: 2,
      blackjack_payout: '6:5',
      dealer_hits_soft_17: true,
      surrender: false,
      double_after_split: true,
    })
    expect(rule('Pago blackjack')).toBe('6:5')
    expect(rule('Rendición')).toBe('No')
    expect(screen.getByText('Blackjack paga 6 a 5 · La banca pide con 17 blando')).toBeInTheDocument()
  })

  it('no deja cambiar las reglas a mitad de ronda', async () => {
    await openTable({ round: roundState() })
    await screen.findByText(/Elige una acción/)

    expect(button('Cambiar reglas')).toBeDisabled()
  })

  it('las ayudas aparecen como próximamente', async () => {
    await openTable()

    const helps = screen.getByRole('region', { name: 'Ayudas' })
    expect(within(helps).getByText('Próximamente')).toBeInTheDocument()
    for (const box of within(helps).getAllByRole('checkbox')) expect(box).toBeDisabled()
  })
})
