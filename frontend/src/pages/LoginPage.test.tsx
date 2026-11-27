import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { createFakeBackend } from '../test/fakeBackend'
import { renderApp } from '../test/renderApp'

const PASSWORD = 'una-clave-larga-123'

describe('Pantalla /login', () => {
  it('muestra el formulario de la maqueta', async () => {
    createFakeBackend()
    renderApp('/login')

    expect(await screen.findByRole('heading', { name: 'Bienvenido de nuevo' })).toBeInTheDocument()
    expect(screen.getByLabelText('Email o nombre de usuario')).toBeInTheDocument()
    expect(screen.getByLabelText('Contraseña')).toHaveAttribute('type', 'password')
    expect(screen.getByRole('checkbox', { name: 'Recordarme' })).toBeChecked()
    expect(screen.getByRole('button', { name: 'Entrar' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Crea una gratis' })).toHaveAttribute('href', '/registro')
    expect(screen.getByText('Solo fichas virtuales. Aquí no se apuesta dinero real.')).toBeInTheDocument()
  })

  it('envía usuario, contraseña y "recordarme" y entra en la aplicación', async () => {
    const backend = createFakeBackend({ users: [{ username: 'sandro' }] })
    const user = userEvent.setup()
    renderApp('/login')

    await user.type(await screen.findByLabelText('Email o nombre de usuario'), 'sandro')
    await user.type(screen.getByLabelText('Contraseña'), PASSWORD)
    await user.click(screen.getByRole('checkbox', { name: 'Recordarme' }))
    await user.click(screen.getByRole('button', { name: 'Entrar' }))

    expect(await screen.findByRole('heading', { name: /Aprende a jugar/ })).toBeInTheDocument()
    expect(backend.requestsTo('/api/users/login/')[0].body).toEqual({
      identifier: 'sandro',
      password: PASSWORD,
      remember: false,
    })
  })

  it('muestra el error del backend si las credenciales no valen', async () => {
    createFakeBackend({ users: [{ username: 'sandro' }] })
    const user = userEvent.setup()
    renderApp('/login')

    await user.type(await screen.findByLabelText('Email o nombre de usuario'), 'sandro')
    await user.type(screen.getByLabelText('Contraseña'), 'otra-cosa-99')
    await user.click(screen.getByRole('button', { name: 'Entrar' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Usuario o contraseña incorrectos.')
    expect(screen.getByRole('heading', { name: 'Bienvenido de nuevo' })).toBeInTheDocument()
  })

  it('tras entrar vuelve a la página protegida que se pidió', async () => {
    createFakeBackend({ users: [{ username: 'sandro' }] })
    const user = userEvent.setup()
    renderApp('/progresar')

    await user.type(await screen.findByLabelText('Email o nombre de usuario'), 'sandro')
    await user.type(screen.getByLabelText('Contraseña'), PASSWORD)
    await user.click(screen.getByRole('button', { name: 'Entrar' }))

    expect(await screen.findByRole('heading', { name: 'Tu progreso' })).toBeInTheDocument()
  })

  it('con sesión iniciada, /login lleva al inicio', async () => {
    createFakeBackend({ users: [{ username: 'sandro' }], loggedInAs: 'sandro' })
    renderApp('/login')
    expect(await screen.findByRole('heading', { name: /Aprende a jugar/ })).toBeInTheDocument()
  })
})
