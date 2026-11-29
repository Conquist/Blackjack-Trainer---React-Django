import { useState, type FormEvent } from 'react'
import { ApiError, api } from '../../api/client'
import type { FieldErrors } from '../../api/types'
import { FormAlert, TextField } from './fields'

const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/

/**
 * Reenvía el email de activación. Si ya se sabe el email (justo tras registrarse) basta el
 * botón; si no, se pide. El backend responde igual exista o no la cuenta.
 */
export function ResendActivation({ email: known }: { email?: string }) {
  const [email, setEmail] = useState(known ?? '')
  const [errors, setErrors] = useState<FieldErrors>({})
  const [notice, setNotice] = useState('')
  const [sending, setSending] = useState(false)

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setNotice('')
    if (!EMAIL_RE.test(email.trim())) {
      setErrors({ email: ['Escribe un email válido.'] })
      return
    }
    setErrors({})
    setSending(true)
    try {
      const { detail } = await api.auth.resendActivation(email.trim())
      setNotice(detail)
    } catch (err) {
      setErrors(
        err instanceof ApiError && err.status === 400
          ? err.fields
          : { non_field_errors: ['No se ha podido reenviar el email. Inténtalo de nuevo.'] },
      )
    } finally {
      setSending(false)
    }
  }

  return (
    <form onSubmit={onSubmit} className="grid gap-3" noValidate>
      <FormAlert messages={errors.non_field_errors ?? []} />
      {!known && (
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
      )}
      <button type="submit" className="btn-ghost w-full py-3 disabled:opacity-60" disabled={sending}>
        Reenviar email
      </button>
      {notice && (
        <p role="status" className="rounded-card bg-bg px-3 py-2.5 text-[0.86rem] text-muted">
          {notice}
        </p>
      )}
    </form>
  )
}
