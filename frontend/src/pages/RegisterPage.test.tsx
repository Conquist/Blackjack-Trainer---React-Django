import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { createFakeBackend } from '../test/fakeBackend'
import { renderApp } from '../test/renderApp'

async function fillForm(
  user: ReturnType<typeof userEvent.setup>,
  { username = 'contador21', email = 'contador21@example.com', password = 'mesa-verde-2026' } = {},
) {
  await user.type(await screen.findByLabelText('Nombre de usuario'), username)
  await user.type(screen.getByLabelText('Email'), email)
  await user.type(screen.getByLabelText('Contraseña'), password)
}

describe('Pantalla /registro', () => {
  it('muestra el formulario de la maqueta', async () => {
    createFakeBackend()
    renderApp('/registro')

    expect(await screen.findByRole('heading', { name: 'Crea tu cuenta' })).toBeInTheDocument()
    expect(screen.getByLabelText('Email')).toHaveAttribute('type', 'email')
    expect(screen.getByLabelText('Contraseña')).toHaveAccessibleDescription(/Mínimo 8 caracteres/)
    expect(screen.getByRole('radio', { name: /Nada/ })).not.toBeChecked()
    expect(screen.getByRole('radio', { name: /Sé jugar/ })).toBeChecked()
    expect(screen.getByRole('radio', { name: /Ya cuento/ })).not.toBeChecked()
    expect(screen.getByRole('checkbox', { name: /18 años/ })).not.toBeChecked()
    expect(screen.getByText(/Empiezas con 1\.000 fichas virtuales/)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Inicia sesión' })).toHaveAttribute('href', '/login')
  })

  // Cambio de requisito (sprint 2, fase 3): la cuenta se activa por email antes de entrar.
  it('crea la cuenta con el nivel elegido y pide revisar el correo sin iniciar sesión', async () => {
    const backend = createFakeBackend()
    const user = userEvent.setup()
    renderApp('/registro')

    await fillForm(user)
    await user.click(screen.getByRole('radio', { name: /Ya cuento/ }))
    await user.click(screen.getByRole('checkbox', { name: /18 años/ }))
    await user.click(screen.getByRole('button', { name: 'Crear cuenta' }))

    expect(await screen.findByRole('heading', { name: 'Revisa tu correo' })).toBeInTheDocument()
    expect(screen.getByText('contador21@example.com')).toBeInTheDocument()
    expect(backend.requestsTo('/api/users/register/')[0].body).toEqual({
      username: 'contador21',
      email: 'contador21@example.com',
      password: 'mesa-verde-2026',
      experience_level: 'counter',
      accept_terms: true,
    })
    expect(backend.state.current).toBeNull()
    expect(backend.state.outbox).toEqual([{ to: 'contador21@example.com', kind: 'activation', link: '/activar/act-1' }])
  })

  it('no envía el registro sin aceptar la casilla de edad y términos', async () => {
    const backend = createFakeBackend()
    const user = userEvent.setup()
    renderApp('/registro')

    await fillForm(user)
    await user.click(screen.getByRole('button', { name: 'Crear cuenta' }))

    expect(backend.requestsTo('/api/users/register/')).toHaveLength(0)
    expect(screen.getByRole('heading', { name: 'Crea tu cuenta' })).toBeInTheDocument()
  })

  it('muestra junto a cada campo los errores del backend (email duplicado y contraseña débil)', async () => {
    createFakeBackend({ users: [{ email: 'contador21@example.com' }] })
    const user = userEvent.setup()
    renderApp('/registro')

    await fillForm(user, { password: 'corta' })
    await user.click(screen.getByRole('checkbox', { name: /18 años/ }))
    await user.click(screen.getByRole('button', { name: 'Crear cuenta' }))

    expect(await screen.findByText('Ya existe una cuenta con este email.')).toBeInTheDocument()
    expect(screen.getByLabelText('Email')).toHaveAccessibleDescription(/Ya existe una cuenta con este email/)
    expect(screen.getByLabelText('Email')).toHaveAttribute('aria-invalid', 'true')
    expect(screen.getByLabelText('Contraseña')).toHaveAccessibleDescription(/demasiado corta/)
    expect(screen.getByRole('heading', { name: 'Crea tu cuenta' })).toBeInTheDocument()
  })
})
