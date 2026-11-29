import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { createFakeBackend } from '../test/fakeBackend'
import { renderApp } from '../test/renderApp'

const NEW = 'nueva-mesa-verde-77'

async function fill(user: ReturnType<typeof userEvent.setup>, password: string, repeat = password) {
  await user.type(await screen.findByLabelText('Nueva contraseña'), password)
  await user.type(screen.getByLabelText('Repite la contraseña'), repeat)
  await user.click(screen.getByRole('button', { name: 'Cambiar contraseña' }))
}

describe('Pantalla /restablecer/:uid/:token', () => {
  it('cambia la contraseña y lleva a iniciar sesión con la nueva', async () => {
    const backend = createFakeBackend({ users: [{ username: 'sandro' }] })
    const user = userEvent.setup()
    renderApp('/restablecer/u1/reset-1')

    expect(await screen.findByRole('heading', { name: 'Elige una contraseña nueva' })).toBeInTheDocument()
    expect(screen.getByLabelText('Nueva contraseña')).toHaveAttribute('type', 'password')
    expect(screen.getByLabelText('Nueva contraseña')).toHaveAccessibleDescription(/Mínimo 8 caracteres/)
    await fill(user, NEW)

    expect(await screen.findByRole('heading', { name: 'Contraseña cambiada' })).toBeInTheDocument()
    expect(backend.requestsTo('/api/users/password/reset/')[0].body).toEqual({ uid: 'u1', token: 'reset-1', password: NEW })

    await user.click(screen.getByRole('link', { name: 'Iniciar sesión' }))
    await user.type(await screen.findByLabelText('Email o nombre de usuario'), 'sandro')
    await user.type(screen.getByLabelText('Contraseña'), NEW)
    await user.click(screen.getByRole('button', { name: 'Entrar' }))
    expect(await screen.findByRole('heading', { name: /Aprende a jugar/ })).toBeInTheDocument()
  })

  it('si las dos contraseñas no coinciden no envía nada', async () => {
    const backend = createFakeBackend({ users: [{}] })
    const user = userEvent.setup()
    renderApp('/restablecer/u1/reset-1')

    await fill(user, NEW, 'otra-cosa-distinta-1')

    expect(screen.getByLabelText('Repite la contraseña')).toHaveAccessibleDescription(/no coinciden/)
    expect(backend.requestsTo('/api/users/password/reset/')).toHaveLength(0)
  })

  it('muestra los errores de los validadores junto al campo', async () => {
    createFakeBackend({ users: [{}] })
    const user = userEvent.setup()
    renderApp('/restablecer/u1/reset-1')

    await fill(user, 'corta')

    expect(await screen.findByLabelText('Nueva contraseña')).toHaveAccessibleDescription(/demasiado corta/)
    expect(screen.getByRole('heading', { name: 'Elige una contraseña nueva' })).toBeInTheDocument()
  })

  it('con un enlace caducado o ya usado lo explica y deja pedir otro', async () => {
    createFakeBackend({ users: [{}] })
    const user = userEvent.setup()
    renderApp('/restablecer/u1/ya-no-vale')

    await fill(user, NEW)

    expect(await screen.findByRole('alert')).toHaveTextContent('El enlace no es válido o ha caducado. Pide uno nuevo.')
    await user.click(screen.getByRole('link', { name: 'Pedir un enlace nuevo' }))
    expect(await screen.findByRole('heading', { name: 'Recupera tu contraseña' })).toBeInTheDocument()
  })
})
