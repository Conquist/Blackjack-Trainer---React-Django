import { render } from '@testing-library/react'
import { MemoryRouter, type InitialEntry } from 'react-router-dom'
import { AppRoutes } from '../AppRoutes'
import { AuthProvider } from '../auth/AuthContext'

/** Monta la aplicación completa (rutas + sesión) empezando en `path` (ruta o `{ pathname, state }`). */
export function renderApp(path: InitialEntry = '/') {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </MemoryRouter>,
  )
}
