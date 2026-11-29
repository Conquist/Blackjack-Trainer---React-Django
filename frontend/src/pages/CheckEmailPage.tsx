import { Link, useLocation } from 'react-router-dom'
import { AuthLayout } from '../components/auth/AuthLayout'
import { ResendActivation } from '../components/auth/ResendActivation'
import { linkClass } from '../components/auth/fields'

/** Tras registrarse: la cuenta está inactiva hasta que se abra el enlace del email. */
export function CheckEmailPage() {
  const email = (useLocation().state as { email?: string } | null)?.email

  return (
    <AuthLayout tabs={false} title="Revisa tu correo">
      <div className="grid gap-4 text-[0.95rem]">
        {email ? (
          <p className="text-muted">
            Te hemos enviado un enlace de activación a <strong className="text-ink">{email}</strong>. Ábrelo para
            activar tu cuenta y empezar a jugar.
          </p>
        ) : (
          <p className="text-muted">
            Te hemos enviado un enlace de activación. Ábrelo para activar tu cuenta y empezar a jugar.
          </p>
        )}
        <p className="rounded-card bg-bg px-3 py-2.5 text-[0.86rem] text-muted">
          El enlace caduca en 24 horas. Si no lo ves, mira en la carpeta de spam o pide otro.
        </p>
        <ResendActivation email={email} />
        <p className="text-center text-[0.88rem]">
          <Link to="/login" className={linkClass}>
            Volver a iniciar sesión
          </Link>
        </p>
      </div>
    </AuthLayout>
  )
}
