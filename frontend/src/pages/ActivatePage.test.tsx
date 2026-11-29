import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { createFakeBackend } from '../test/fakeBackend'
import { renderApp } from '../test/renderApp'

describe('Pantalla /activar/:token', () => {
  it('activa la cuenta con un enlace válido y lleva a iniciar sesión', async () => {
    const backend = createFakeBackend({ users: [{ username: 'nuevo', is_active: false }] })
    renderApp('/activar/act-1')

    expect(await screen.findByRole('heading', { name: 'Cuenta activada' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Iniciar sesión' })).toHaveAttribute('href', '/login')
    expect(backend.requestsTo('/api/users/activate/')).toHaveLength(1)
    expect(backend.requestsTo('/api/users/activate/')[0].body).toEqual({ token: 'act-1' })
    expect(backend.state.users[0].is_active).toBe(true)
  })

  it('mientras activa, lo dice', async () => {
    createFakeBackend({ users: [{ is_active: false }] })
    renderApp('/activar/act-1')
    expect(screen.getByText('Activando tu cuenta…')).toBeInTheDocument()
    expect(await screen.findByRole('heading', { name: 'Cuenta activada' })).toBeInTheDocument()
  })

  it('con un enlace manipulado explica el error y deja pedir otro', async () => {
    const backend = createFakeBackend({ users: [{ email: 'nuevo@example.com', is_active: false }] })
    const user = userEvent.setup()
    renderApp('/activar/esto-no-vale')

    expect(await screen.findByRole('heading', { name: 'No hemos podido activar tu cuenta' })).toBeInTheDocument()
    expect(screen.getByText('El enlace de activación no es válido.')).toBeInTheDocument()

    await user.type(screen.getByLabelText('Email'), 'nuevo@example.com')
    await user.click(screen.getByRole('button', { name: 'Reenviar email' }))

    expect(await screen.findByRole('status')).toHaveTextContent(/te hemos enviado un enlace nuevo/)
    expect(backend.state.outbox).toHaveLength(1)
  })

  it('con un enlace caducado lo dice y deja pedir otro', async () => {
    createFakeBackend()
    renderApp('/activar/caducado-1')

    expect(await screen.findByText('El enlace de activación ha caducado. Pide uno nuevo.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Reenviar email' })).toBeInTheDocument()
  })

  it('con un enlace ya usado manda a iniciar sesión', async () => {
    createFakeBackend({ users: [{ is_active: true }] })
    renderApp('/activar/act-1')

    expect(await screen.findByText('Esta cuenta ya está activada. Inicia sesión.')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Iniciar sesión' })).toHaveAttribute('href', '/login')
    expect(screen.queryByRole('button', { name: 'Reenviar email' })).not.toBeInTheDocument()
  })
})
