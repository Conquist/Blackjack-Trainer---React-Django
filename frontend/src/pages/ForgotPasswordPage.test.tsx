import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { RESET_SENT, createFakeBackend } from '../test/fakeBackend'
import { renderApp } from '../test/renderApp'

describe('Pantalla /recuperar', () => {
  it('pide el email y envía el enlace de recuperación', async () => {
    const backend = createFakeBackend({ users: [{ email: 'sandro@example.com' }] })
    const user = userEvent.setup()
    renderApp('/recuperar')

    expect(await screen.findByRole('heading', { name: 'Recupera tu contraseña' })).toBeInTheDocument()
    await user.type(screen.getByLabelText('Email'), 'sandro@example.com')
    await user.click(screen.getByRole('button', { name: 'Enviar enlace' }))

    expect(await screen.findByRole('status')).toHaveTextContent(RESET_SENT)
    expect(screen.getByText(/caduca en 1 hora/)).toBeInTheDocument()
    expect(backend.requestsTo('/api/users/password/forgot/')[0].body).toEqual({ email: 'sandro@example.com' })
    expect(backend.state.outbox).toEqual([{ to: 'sandro@example.com', kind: 'reset', link: '/restablecer/u1/reset-1' }])
  })

  it('con un email que no existe muestra el mismo mensaje', async () => {
    const backend = createFakeBackend()
    const user = userEvent.setup()
    renderApp('/recuperar')

    await user.type(await screen.findByLabelText('Email'), 'nadie@example.com')
    await user.click(screen.getByRole('button', { name: 'Enviar enlace' }))

    expect(await screen.findByRole('status')).toHaveTextContent(RESET_SENT)
    expect(backend.state.outbox).toEqual([])
  })

  it('valida el formato del email antes de enviarlo', async () => {
    const backend = createFakeBackend()
    const user = userEvent.setup()
    renderApp('/recuperar')

    await user.type(await screen.findByLabelText('Email'), 'no-es-un-email')
    await user.click(screen.getByRole('button', { name: 'Enviar enlace' }))

    expect(screen.getByLabelText('Email')).toHaveAccessibleDescription(/email válido/)
    expect(backend.requestsTo('/api/users/password/forgot/')).toHaveLength(0)
  })

  it('vuelve al inicio de sesión', async () => {
    createFakeBackend()
    renderApp('/recuperar')
    expect(await screen.findByRole('link', { name: 'Volver a iniciar sesión' })).toHaveAttribute('href', '/login')
  })
})
