import { useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ApiError, api } from '../api/client'
import { AuthLayout } from '../components/auth/AuthLayout'
import { ResendActivation } from '../components/auth/ResendActivation'
import { submitClass } from '../components/auth/fields'

type Result =
  | { status: 'loading' }
  | { status: 'ok'; detail: string }
  | { status: 'error'; code: string | null; detail: string }

/** Abre el enlace de activación del email: activa la cuenta y lleva a iniciar sesión. */
export function ActivatePage() {
  const { token = '' } = useParams()
  const [result, setResult] = useState<Result>({ status: 'loading' })
  // El enlace es de un solo uso: se envía una vez aunque el efecto se monte dos veces (StrictMode).
  const sent = useRef<string | null>(null)

  useEffect(() => {
    if (sent.current === token) return
    sent.current = token
    api.auth
      .activate(token)
      .then(({ detail }) => setResult({ status: 'ok', detail }))
      .catch((err) =>
        setResult({
          status: 'error',
          code: err instanceof ApiError ? err.code : null,
          detail: err instanceof ApiError ? err.message : 'No se ha podido activar la cuenta. Inténtalo de nuevo.',
        }),
      )
  }, [token])

  if (result.status === 'loading') {
    return (
      <AuthLayout tabs={false} title="Activar cuenta">
        <p role="status" className="text-muted">
          Activando tu cuenta…
        </p>
      </AuthLayout>
    )
  }

  const toLogin = (
    <Link to="/login" className={`${submitClass} text-center`}>
      Iniciar sesión
    </Link>
  )

  if (result.status === 'ok') {
    return (
      <AuthLayout tabs={false} title="Cuenta activada">
        <div className="grid gap-4">
          <p className="text-muted">{result.detail}</p>
          {toLogin}
        </div>
      </AuthLayout>
    )
  }

  return (
    <AuthLayout tabs={false} title={result.code === 'used' ? 'Cuenta ya activada' : 'No hemos podido activar tu cuenta'}>
      <div className="grid gap-4">
        <p className="rounded-card border border-bad/40 bg-bad/10 px-3 py-2.5 text-[0.9rem] text-ink">{result.detail}</p>
        {result.code === 'used' ? (
          toLogin
        ) : (
          <>
            <p className="text-[0.9rem] text-muted">Escribe tu email y te enviaremos un enlace nuevo.</p>
            <ResendActivation />
          </>
        )}
      </div>
    </AuthLayout>
  )
}
