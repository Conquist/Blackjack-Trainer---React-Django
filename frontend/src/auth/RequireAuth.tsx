import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from './useAuth'

/** Rutas privadas: sin sesión redirige a /login recordando a dónde se quería ir. */
export function RequireAuth() {
  const { status } = useAuth()
  const location = useLocation()

  if (status === 'loading') return <AuthLoading />
  if (status === 'anonymous') return <Navigate to="/login" replace state={{ from: location }} />
  return <Outlet />
}

/** Rutas de invitado (/login, /registro): con sesión iniciada lleva a la página pedida o al inicio. */
export function GuestOnly() {
  const { status } = useAuth()
  const location = useLocation()
  const from = (location.state as { from?: { pathname?: string } } | null)?.from?.pathname ?? '/'

  if (status === 'loading') return <AuthLoading />
  if (status === 'authenticated') return <Navigate to={from} replace />
  return <Outlet />
}

function AuthLoading() {
  return (
    <p role="status" className="grid min-h-dvh place-items-center text-muted">
      Comprobando la sesión…
    </p>
  )
}
