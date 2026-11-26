import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { describe, expect, it } from 'vitest'
import { createFakeBackend } from '../test/fakeBackend'
import { renderApp } from '../test/renderApp'
import { AuthProvider } from './AuthContext'
import { RequireAuth } from './RequireAuth'

function renderProtected() {
  return render(
    <MemoryRouter initialEntries={['/privada']}>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<p>Pantalla de login</p>} />
          <Route element={<RequireAuth />}>
            <Route path="/privada" element={<p>Contenido privado</p>} />
          </Route>
        </Routes>
      </AuthProvider>
    </MemoryRouter>,
  )
}

describe('RequireAuth', () => {
  it('sin sesión redirige a /login', async () => {
    createFakeBackend()
    renderProtected()
    expect(await screen.findByText('Pantalla de login')).toBeInTheDocument()
    expect(screen.queryByText('Contenido privado')).not.toBeInTheDocument()
  })

  it('con sesión muestra la página', async () => {
    createFakeBackend({ users: [{ username: 'sandro' }], loggedInAs: 'sandro' })
    renderProtected()
    expect(await screen.findByText('Contenido privado')).toBeInTheDocument()
  })

  it('no muestra contenido privado mientras comprueba la sesión', () => {
    createFakeBackend({ users: [{ username: 'sandro' }], loggedInAs: 'sandro' })
    renderProtected()
    expect(screen.queryByText('Contenido privado')).not.toBeInTheDocument()
    expect(screen.queryByText('Pantalla de login')).not.toBeInTheDocument()
  })

  it.each(['/', '/jugar', '/aprender', '/entrenar', '/progresar'])(
    'la ruta %s de la aplicación está protegida',
    async (path) => {
      createFakeBackend()
      renderApp(path)
      expect(await screen.findByRole('heading', { name: 'Bienvenido de nuevo' })).toBeInTheDocument()
    },
  )
})
