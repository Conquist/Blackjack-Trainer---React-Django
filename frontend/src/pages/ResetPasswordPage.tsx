import { useState, type FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ApiError, api } from '../api/client'
import type { FieldErrors } from '../api/types'
import { AuthLayout } from '../components/auth/AuthLayout'
import { FormAlert, TextField, linkClass, submitClass } from '../components/auth/fields'

/** Enlace del email de recuperación: fija la contraseña nueva (validada por Django). */
export function ResetPasswordPage() {
  const { uid = '', token = '' } = useParams()
  const [password, setPassword] = useState('')
  const [repeat, setRepeat] = useState('')
  const [errors, setErrors] = useState<FieldErrors>({})
  const [invalidLink, setInvalidLink] = useState('')
  const [done, setDone] = useState('')
  const [sending, setSending] = useState(false)

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setInvalidLink('')
    if (password !== repeat) {
      setErrors({ repeat: ['Las contraseñas no coinciden.'] })
      return
    }
    setErrors({})
    setSending(true)
    try {
      const { detail } = await api.auth.resetPassword({ uid, token, password })
      setDone(detail)
    } catch (err) {
      if (err instanceof ApiError && err.code === 'invalid_token') setInvalidLink(err.message)
      else if (err instanceof ApiError && err.status === 400) setErrors(err.fields)
      else setErrors({ non_field_errors: ['No se ha podido cambiar la contraseña. Inténtalo de nuevo.'] })
    } finally {
      setSending(false)
    }
  }

  if (done) {
    return (
      <AuthLayout tabs={false} title="Contraseña cambiada">
        <div className="grid gap-4">
          <p className="text-muted">{done}</p>
          <Link to="/login" className={`${submitClass} text-center`}>
            Iniciar sesión
          </Link>
        </div>
      </AuthLayout>
    )
  }

  const general = [invalidLink, ...(errors.non_field_errors ?? [])].filter(Boolean)

  return (
    <AuthLayout tabs={false} title="Elige una contraseña nueva">
      <form onSubmit={onSubmit} className="grid gap-4" noValidate>
        <FormAlert messages={general} />
        {invalidLink && (
          <p className="-mt-2 text-[0.86rem]">
            <Link to="/recuperar" className={linkClass}>
              Pedir un enlace nuevo
            </Link>
          </p>
        )}
        <TextField
          label="Nueva contraseña"
          type="password"
          autoComplete="new-password"
          required
          hint="Mínimo 8 caracteres. Que no sea solo números ni se parezca a tu usuario."
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          errors={errors.password}
        />
        <TextField
          label="Repite la contraseña"
          type="password"
          autoComplete="new-password"
          required
          value={repeat}
          onChange={(e) => setRepeat(e.target.value)}
          errors={errors.repeat}
        />
        <button type="submit" className={submitClass} disabled={sending}>
          Cambiar contraseña
        </button>
      </form>
    </AuthLayout>
  )
}
