import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { ApiError, api } from '../api/client'
import type { FieldErrors } from '../api/types'
import { AuthLayout } from '../components/auth/AuthLayout'
import { FormAlert, TextField, linkClass, submitClass } from '../components/auth/fields'

const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/

/** «¿Olvidaste tu contraseña?»: pide el email y el backend envía el enlace (sin decir si existe). */
export function ForgotPasswordPage() {
  const [email, setEmail] = useState('')
  const [errors, setErrors] = useState<FieldErrors>({})
  const [sent, setSent] = useState('')
  const [sending, setSending] = useState(false)

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    if (!EMAIL_RE.test(email.trim())) {
      setErrors({ email: ['Escribe un email válido.'] })
      return
    }
    setErrors({})
    setSending(true)
    try {
      const { detail } = await api.auth.forgotPassword(email.trim())
      setSent(detail)
    } catch (err) {
      setErrors(
        err instanceof ApiError && err.status === 400
          ? err.fields
          : { non_field_errors: ['No se ha podido enviar el email. Inténtalo de nuevo.'] },
      )
    } finally {
      setSending(false)
    }
  }

  return (
    <AuthLayout tabs={false} title="Recupera tu contraseña">
      {sent ? (
        <div className="grid gap-4">
          <p role="status" className="text-muted">
            {sent}
          </p>
          <p className="rounded-card bg-bg px-3 py-2.5 text-[0.86rem] text-muted">
            El enlace caduca en 1 hora y solo sirve una vez. Si no lo ves, mira en la carpeta de spam.
          </p>
        </div>
      ) : (
        <form onSubmit={onSubmit} className="grid gap-4" noValidate>
          <p className="text-[0.95rem] text-muted">
            Escribe el email de tu cuenta y te enviaremos un enlace para elegir una contraseña nueva.
          </p>
          <FormAlert messages={errors.non_field_errors ?? []} />
          <TextField
            label="Email"
            type="email"
            autoComplete="email"
            placeholder="tu@email.com"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            errors={errors.email}
          />
          <button type="submit" className={submitClass} disabled={sending}>
            Enviar enlace
          </button>
        </form>
      )}
      <p className="text-center text-[0.88rem]">
        <Link to="/login" className={linkClass}>
          Volver a iniciar sesión
        </Link>
      </p>
    </AuthLayout>
  )
}
