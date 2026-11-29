import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { createFakeBackend } from '../test/fakeBackend'
import { renderApp } from '../test/renderApp'

const RESENT = 'Si hay una cuenta pendiente de activar con ese email, te hemos enviado un enlace nuevo.'

describe('Pantalla /revisa-tu-correo', () => {
  it('tras registrarse explica que hay que abrir el enlace y permite reenviarlo', async () => {
    const backend = createFakeBackend()
    const user = userEvent.setup()
    renderApp({ pathname: '/revisa-tu-correo', state: { email: 'nuevo@example.com' } })

    expect(await screen.findByRole('heading', { name: 'Revisa tu correo' })).toBeInTheDocument()
    expect(screen.getByText('nuevo@example.com')).toBeInTheDocument()
    expect(screen.getByText(/caduca en 24 horas/)).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Reenviar email' }))

    expect(await screen.findByRole('status')).toHaveTextContent(RESENT)
    expect(backend.requestsTo('/api/users/activation/resend/')[0].body).toEqual({ email: 'nuevo@example.com' })
  })

  it('sin email conocido (p. ej. al recargar) pide el email para reenviar', async () => {
    const backend = createFakeBackend({ users: [{ email: 'pendiente@example.com', is_active: false }] })
    const user = userEvent.setup()
    renderApp('/revisa-tu-correo')

    await user.type(await screen.findByLabelText('Email'), 'pendiente@example.com')
    await user.click(screen.getByRole('button', { name: 'Reenviar email' }))

    expect(await screen.findByRole('status')).toHaveTextContent(RESENT)
    expect(backend.state.outbox).toEqual([{ to: 'pendiente@example.com', kind: 'activation', link: '/activar/act-1' }])
  })

  it('muestra el error de validación del email', async () => {
    createFakeBackend()
    const user = userEvent.setup()
    renderApp('/revisa-tu-correo')

    await user.type(await screen.findByLabelText('Email'), 'no-es-un-email')
    await user.click(screen.getByRole('button', { name: 'Reenviar email' }))

    expect(await screen.findByLabelText('Email')).toHaveAccessibleDescription(/email válido/)
  })

  it('enlaza con el inicio de sesión', async () => {
    createFakeBackend()
    renderApp('/revisa-tu-correo')
    expect(await screen.findByRole('link', { name: 'Volver a iniciar sesión' })).toHaveAttribute('href', '/login')
  })
})
