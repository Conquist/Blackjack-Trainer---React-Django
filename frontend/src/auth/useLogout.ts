import { useNavigate } from 'react-router-dom'
import { useAuth } from './useAuth'

/** Cierra la sesión y lleva a /login. */
export function useLogout() {
  const { logout } = useAuth()
  const navigate = useNavigate()
  return async () => {
    await logout()
    navigate('/login', { replace: true })
  }
}
