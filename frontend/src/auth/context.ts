import { createContext } from 'react'
import type { LoginPayload, RegisterPayload, User } from '../api/types'

export type AuthState =
  | { status: 'loading'; user: null }
  | { status: 'anonymous'; user: null }
  | { status: 'authenticated'; user: User }

export type AuthValue = AuthState & {
  login: (payload: LoginPayload) => Promise<void>
  /** Crea la cuenta (inactiva): no inicia sesión. */
  register: (payload: RegisterPayload) => Promise<void>
  logout: () => Promise<void>
  /** Actualiza el saldo mostrado tras una jugada (la API lo devuelve en cada respuesta de la mesa). */
  setBalance: (balance: string) => void
  /** Recarga el saldo virtual hasta 1.000 fichas. */
  reload: () => Promise<void>
}

export const AuthContext = createContext<AuthValue | null>(null)
