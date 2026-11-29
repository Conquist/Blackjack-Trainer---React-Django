import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'
import { api } from '../api/client'
import type { LoginPayload, RegisterPayload } from '../api/types'
import { AuthContext, type AuthState } from './context'

/** Guarda el usuario de la sesión. Al montar pregunta a /me si ya hay una sesión abierta. */
export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<AuthState>({ status: 'loading', user: null })

  useEffect(() => {
    let active = true
    api.auth
      .me()
      .then((user) => active && setState({ status: 'authenticated', user }))
      .catch(() => active && setState({ status: 'anonymous', user: null }))
    return () => {
      active = false
    }
  }, [])

  const login = useCallback(async (payload: LoginPayload) => {
    const user = await api.auth.login(payload)
    setState({ status: 'authenticated', user })
  }, [])

  // El registro no inicia sesión: la cuenta se activa antes con el enlace del email.
  const register = useCallback(async (payload: RegisterPayload) => {
    await api.auth.register(payload)
  }, [])

  const logout = useCallback(async () => {
    await api.auth.logout()
    setState({ status: 'anonymous', user: null })
  }, [])

  const setBalance = useCallback((balance: string) => {
    setState((s) => (s.status === 'authenticated' ? { ...s, user: { ...s.user, virtual_balance: balance } } : s))
  }, [])

  const reload = useCallback(async () => {
    const user = await api.auth.reload()
    setState({ status: 'authenticated', user })
  }, [])

  const value = useMemo(
    () => ({ ...state, login, register, logout, setBalance, reload }),
    [state, login, register, logout, setBalance, reload],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
