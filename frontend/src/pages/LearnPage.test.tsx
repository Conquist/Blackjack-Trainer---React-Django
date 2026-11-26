import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { createFakeBackend } from '../test/fakeBackend'
import { renderApp } from '../test/renderApp'

const loggedIn = (extra: Parameters<typeof createFakeBackend>[0] = {}) =>
  createFakeBackend({ users: [{ username: 'sandro' }], loggedInAs: 'sandro', ...extra })

const index = () => screen.getByRole('navigation', { name: 'Índice de la academia' })
const stepper = () => screen.getByRole('navigation', { name: 'Navegación entre lecciones' })
const lessonTitle = () => screen.findByRole('heading', { level: 2 })

describe('Pantalla Aprender (academia)', () => {
  it('muestra la cabecera de la maqueta', async () => {
    loggedIn()
    renderApp('/aprender')

    expect(await screen.findByRole('heading', { level: 1, name: 'Academia' })).toBeInTheDocument()
    expect(screen.getByText(/^Siete niveles, de las reglas al conteo de cartas\./)).toBeInTheDocument()
    expect(screen.getByText(/Puedes leer cualquier lección cuando quieras/)).toBeInTheDocument()
  })

  it('pinta el índice con los niveles y sus lecciones en orden', async () => {
    loggedIn()
    renderApp('/aprender')

    await screen.findByRole('navigation', { name: 'Índice de la academia' })
    const levels = within(index()).getAllByRole('heading', { level: 3 })
    expect(levels).toHaveLength(2)
    expect(levels[0]).toHaveTextContent(/^1\s*Reglas del juego$/)
    expect(levels[1]).toHaveTextContent(/^4\s*Conteo Hi-Lo$/)

    const links = within(index()).getAllByRole('link')
    expect(links.map((a) => a.textContent)).toEqual([
      'El objetivo',
      'El valor de las cartas',
      'Los valores Hi-Lo',
      'El Running Count en la práctica',
    ])
    expect(links[2]).toHaveAttribute('href', '/aprender/los-valores-hi-lo')
  })

  it('sin slug abre la primera lección con su nivel, minutos y párrafos', async () => {
    loggedIn()
    renderApp('/aprender')

    expect(await lessonTitle()).toHaveTextContent('El objetivo')
    expect(screen.getByText('Nivel 1 · Reglas del juego')).toBeInTheDocument()
    expect(screen.getByText('3 min de lectura')).toBeInTheDocument()
    expect(screen.getByText(/Ganas a la banca si terminas más cerca de 21/)).toBeInTheDocument()
    expect(screen.getByText(/Un As y una carta de valor 10/)).toBeInTheDocument()
    expect(within(index()).getByRole('link', { name: 'El objetivo' })).toHaveAttribute('aria-current', 'page')
  })

  it('pinta las listas del cuerpo de la lección como listas', async () => {
    loggedIn()
    renderApp('/aprender/el-valor-de-las-cartas')
    await lessonTitle()

    const list = within(screen.getByRole('article')).getByRole('list')
    expect(within(list).getAllByRole('listitem').map((li) => li.textContent)).toEqual([
      'Figuras: valen 10.',
      'As: vale 1 u 11.',
    ])
    expect(screen.getByText('Del 2 al 9 valen lo que marcan.')).toBeInTheDocument()
  })

  it('abre una lección directamente por su URL', async () => {
    loggedIn()
    renderApp('/aprender/el-running-count-en-la-practica')

    expect(await lessonTitle()).toHaveTextContent('El Running Count en la práctica')
    expect(screen.getByText('Nivel 4 · Conteo Hi-Lo')).toBeInTheDocument()
    expect(screen.getByText('6 min de lectura')).toBeInTheDocument()
  })

  it('al elegir una lección del índice la muestra y la marca como actual', async () => {
    loggedIn()
    const user = userEvent.setup()
    renderApp('/aprender')
    await lessonTitle()

    await user.click(within(index()).getByRole('link', { name: 'Los valores Hi-Lo' }))

    expect(await screen.findByRole('heading', { level: 2, name: 'Los valores Hi-Lo' })).toBeInTheDocument()
    expect(screen.getByText('8 min de lectura')).toBeInTheDocument()
    expect(within(index()).getByRole('link', { name: 'Los valores Hi-Lo' })).toHaveAttribute('aria-current', 'page')
    expect(within(index()).getByRole('link', { name: 'El objetivo' })).not.toHaveAttribute('aria-current')
  })

  it('la primera lección solo tiene "siguiente"', async () => {
    loggedIn()
    renderApp('/aprender/el-objetivo')
    await lessonTitle()

    const links = within(stepper()).getAllByRole('link')
    expect(links).toHaveLength(1)
    expect(links[0]).toHaveTextContent('El valor de las cartas')
    expect(links[0]).toHaveAttribute('href', '/aprender/el-valor-de-las-cartas')
  })

  it('la última lección solo tiene "anterior"', async () => {
    loggedIn()
    renderApp('/aprender/el-running-count-en-la-practica')
    await lessonTitle()

    const links = within(stepper()).getAllByRole('link')
    expect(links).toHaveLength(1)
    expect(links[0]).toHaveTextContent('Los valores Hi-Lo')
  })

  it('"siguiente" salta al nivel siguiente y "anterior" vuelve', async () => {
    loggedIn()
    const user = userEvent.setup()
    renderApp('/aprender/el-valor-de-las-cartas')
    await lessonTitle()

    await user.click(within(stepper()).getByRole('link', { name: /Los valores Hi-Lo/ }))
    expect(await screen.findByText('Nivel 4 · Conteo Hi-Lo')).toBeInTheDocument()
    expect(screen.getByRole('heading', { level: 2 })).toHaveTextContent('Los valores Hi-Lo')

    await user.click(within(stepper()).getByRole('link', { name: /El valor de las cartas/ }))
    expect(await screen.findByText('Nivel 1 · Reglas del juego')).toBeInTheDocument()
    expect(screen.getByRole('heading', { level: 2 })).toHaveTextContent('El valor de las cartas')
  })

  it('al cambiar de lección lleva la vista a la lección, pero no al entrar en la página', async () => {
    const scrolled: Element[] = []
    Element.prototype.scrollIntoView = vi.fn(function (this: Element) {
      scrolled.push(this)
    })
    loggedIn()
    const user = userEvent.setup()
    renderApp('/aprender/el-objetivo')
    await lessonTitle()
    expect(scrolled).toHaveLength(0)

    await user.click(within(stepper()).getByRole('link', { name: /El valor de las cartas/ }))
    await screen.findByRole('heading', { level: 2, name: 'El valor de las cartas' })

    expect(scrolled).toHaveLength(1)
    expect(scrolled[0]).toBe(screen.getByRole('article'))
  })

  it('con un slug que no existe avisa y deja volver a la academia', async () => {
    loggedIn()
    renderApp('/aprender/no-existe')

    expect(await screen.findByText('No encontramos esta lección.')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Volver a la academia' })).toHaveAttribute('href', '/aprender')
    expect(index()).toBeInTheDocument()
  })

  it('si la API falla muestra un error en vez de quedarse cargando', async () => {
    loggedIn({ academyDown: true })
    renderApp('/aprender')

    expect(await screen.findByRole('alert')).toHaveTextContent('Error interno del servidor.')
  })

  it('con la academia vacía lo dice', async () => {
    loggedIn({ academy: [] })
    renderApp('/aprender')

    expect(await screen.findByText('Todavía no hay lecciones.')).toBeInTheDocument()
  })

  it('"Aprender" sigue activo en la barra lateral dentro de una lección', async () => {
    loggedIn()
    renderApp('/aprender/los-valores-hi-lo')
    await lessonTitle()

    expect(screen.getByRole('link', { name: 'Aprender' })).toHaveAttribute('aria-current', 'page')
  })

  it('pinta la ilustración de la lección', async () => {
    loggedIn()
    renderApp('/aprender/los-valores-hi-lo')
    await lessonTitle()

    expect(within(screen.getByRole('article')).getByRole('img', { name: /Valores Hi-Lo/ })).toBeInTheDocument()
  })

  it('una ilustración desconocida no rompe la lección', async () => {
    loggedIn()
    renderApp('/aprender/el-running-count-en-la-practica')

    expect(await lessonTitle()).toHaveTextContent('El Running Count en la práctica')
    expect(screen.getByText('Ve sumando carta a carta.')).toBeInTheDocument()
    expect(within(screen.getByRole('article')).queryByRole('img')).not.toBeInTheDocument()
  })
})

describe('Test Hi-Lo opcional', () => {
  const option = (name: string) => within(screen.getByRole('group', { name: 'Respuestas' })).getByRole('button', { name })

  it('aparece en la lección que lo tiene, con las cartas y las opciones con signo', async () => {
    loggedIn()
    renderApp('/aprender/los-valores-hi-lo')

    expect(await screen.findByRole('heading', { name: 'Pruébalo (opcional)' })).toBeInTheDocument()
    expect(screen.getByText('K, 4, 7, 2, A, 5')).toBeInTheDocument()
    expect(screen.getByText(/¿Cuál es el Running Count\?/)).toBeInTheDocument()
    const buttons = within(screen.getByRole('group', { name: 'Respuestas' })).getAllByRole('button')
    expect(buttons.map((b) => b.textContent)).toEqual(['−1', '0', '+1', '+2'])
  })

  it('no aparece en las lecciones sin test', async () => {
    loggedIn()
    renderApp('/aprender/el-objetivo')
    await lessonTitle()

    expect(screen.queryByText('Pruébalo (opcional)')).not.toBeInTheDocument()
  })

  it('una respuesta incorrecta da la pista y marca la opción', async () => {
    loggedIn()
    const user = userEvent.setup()
    renderApp('/aprender/los-valores-hi-lo')
    await screen.findByRole('heading', { name: 'Pruébalo (opcional)' })

    await user.click(option('+2'))

    expect(screen.getByRole('status')).toHaveTextContent('Casi. Repasa: K y A restan')
    expect(option('+2')).toHaveAttribute('aria-pressed', 'true')
    expect(option('+1')).toHaveAttribute('aria-pressed', 'false')
  })

  it('la respuesta correcta lo confirma y se puede cambiar de opinión', async () => {
    loggedIn()
    const user = userEvent.setup()
    renderApp('/aprender/los-valores-hi-lo')
    await screen.findByRole('heading', { name: 'Pruébalo (opcional)' })

    await user.click(option('0'))
    await user.click(option('+1'))

    expect(screen.getByRole('status')).toHaveTextContent('Bien: K −1, 4 +1, 7 0, 2 +1, A −1, 5 +1 = +1.')
    expect(option('+1')).toHaveAttribute('aria-pressed', 'true')
    expect(option('0')).toHaveAttribute('aria-pressed', 'false')
  })

  it('al salir de la lección y volver, el test empieza de cero', async () => {
    loggedIn()
    const user = userEvent.setup()
    renderApp('/aprender/los-valores-hi-lo')
    await screen.findByRole('heading', { name: 'Pruébalo (opcional)' })

    await user.click(option('+1'))
    await user.click(within(stepper()).getByRole('link', { name: /El Running Count en la práctica/ }))
    await screen.findByRole('heading', { level: 2, name: 'El Running Count en la práctica' })
    await user.click(within(stepper()).getByRole('link', { name: /Los valores Hi-Lo/ }))
    await screen.findByRole('heading', { name: 'Pruébalo (opcional)' })

    expect(screen.getByRole('status')).toBeEmptyDOMElement()
    expect(option('+1')).toHaveAttribute('aria-pressed', 'false')
  })
})
