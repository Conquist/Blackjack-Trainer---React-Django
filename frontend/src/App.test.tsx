import { cleanup, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { createFakeBackend } from './test/fakeBackend'
import { renderApp } from './test/renderApp'

describe('cabecera con sesión', () => {
  it('muestra el saldo real del usuario y su inicial en el avatar', async () => {
    createFakeBackend({ users: [{ username: 'sandro', virtual_balance: '250.50' }], loggedInAs: 'sandro' })
    renderApp('/')

    const header = await screen.findByRole('banner')
    expect(await within(header).findByText('250,50')).toBeInTheDocument()
    expect(within(header).getByRole('button', { name: /Cerrar sesión/ })).toHaveTextContent('S')
  })

  it('el avatar cierra la sesión y lleva a /login', async () => {
    const backend = createFakeBackend({ users: [{ username: 'sandro' }], loggedInAs: 'sandro' })
    const user = userEvent.setup()
    renderApp('/jugar')

    const header = await screen.findByRole('banner')
    await user.click(await within(header).findByRole('button', { name: /Cerrar sesión/ }))

    expect(await screen.findByRole('heading', { name: 'Bienvenido de nuevo' })).toBeInTheDocument()
    expect(backend.state.current).toBeNull()
  })

  it('el enlace "Cerrar sesión" de la barra lateral también cierra la sesión', async () => {
    const backend = createFakeBackend({ users: [{ username: 'sandro' }], loggedInAs: 'sandro' })
    const user = userEvent.setup()
    renderApp('/')

    const sidebar = await screen.findByRole('complementary')
    await user.click(within(sidebar).getByRole('button', { name: 'Cerrar sesión' }))

    expect(await screen.findByRole('heading', { name: 'Bienvenido de nuevo' })).toBeInTheDocument()
    expect(backend.state.current).toBeNull()
  })
})

describe('flujo completo', () => {
  // Cambio de requisito (sprint 2, fase 3): tras registrarse hay que activar la cuenta por email.
  it('registro → revisa tu correo → activar → login → inicio con 1.000 fichas → cerrar sesión → login → inicio', async () => {
    const backend = createFakeBackend()
    const user = userEvent.setup()
    renderApp('/')

    // Sin sesión acaba en el login; desde ahí va al registro.
    await user.click(await screen.findByRole('link', { name: 'Crea una gratis' }))
    await user.type(await screen.findByLabelText('Nombre de usuario'), 'contador21')
    await user.type(screen.getByLabelText('Email'), 'contador21@example.com')
    await user.type(screen.getByLabelText('Contraseña'), 'mesa-verde-2026')
    await user.click(screen.getByRole('checkbox', { name: /18 años/ }))
    await user.click(screen.getByRole('button', { name: 'Crear cuenta' }))
    expect(await screen.findByRole('heading', { name: 'Revisa tu correo' })).toBeInTheDocument()

    // Se abre el enlace del email en una pestaña nueva.
    cleanup()
    renderApp(backend.state.outbox[0].link)
    await user.click(await screen.findByRole('link', { name: 'Iniciar sesión' }))
    await user.type(await screen.findByLabelText('Email o nombre de usuario'), 'contador21')
    await user.type(screen.getByLabelText('Contraseña'), 'mesa-verde-2026')
    await user.click(screen.getByRole('button', { name: 'Entrar' }))

    const header = await screen.findByRole('banner')
    expect(await within(header).findByText('1.000,00')).toBeInTheDocument()
    expect(within(header).getByRole('button', { name: /Cerrar sesión/ })).toHaveTextContent('C')

    await user.click(within(header).getByRole('button', { name: /Cerrar sesión/ }))
    await user.type(await screen.findByLabelText('Email o nombre de usuario'), 'contador21@example.com')
    await user.type(screen.getByLabelText('Contraseña'), 'mesa-verde-2026')
    await user.click(screen.getByRole('button', { name: 'Entrar' }))

    expect(await screen.findByRole('heading', { name: /Aprende a jugar/ })).toBeInTheDocument()
  })
})
