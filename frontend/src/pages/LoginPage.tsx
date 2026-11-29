import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { ApiError } from '../api/client'
import { useAuth } from '../auth/useAuth'
import { AuthLayout } from '../components/auth/AuthLayout'
import { Checkbox, FormAlert, TextField, linkClass, submitClass } from '../components/auth/fields'

export function LoginPage() {
  const { login } = useAuth()
  const [identifier, setIdentifier] = useState('')
  const [password, setPassword] = useState('')
  const [remember, setRemember] = useState(true)
  const [errors, setErrors] = useState<string[]>([])
  const [inactive, setInactive] = useState(false)
  const [notice, setNotice] = useState('')
  const [sending, setSending] = useState(false)

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setErrors([])
    setInactive(false)
    setSending(true)
    try {
      // Al iniciar sesión, GuestOnly redirige a la página pedida.
      await login({ identifier, password, remember })
    } catch (err) {
      setErrors(loginErrors(err))
      setInactive(err instanceof ApiError && err.code === 'inactive')
      setSending(false)
    }
  }

  return (
    <AuthLayout title="Bienvenido de nuevo">
      <form onSubmit={onSubmit} className="grid gap-4" noValidate>
        <FormAlert messages={errors} />
        {inactive && (
          <p className="-mt-2 text-[0.86rem]">
            <Link
              to="/revisa-tu-correo"
              state={identifier.includes('@') ? { email: identifier.trim() } : undefined}
              className={linkClass}
            >
              Reenviar el email de activación
            </Link>
          </p>
        )}
        <TextField
          label="Email o nombre de usuario"
          autoComplete="username"
          required
          value={identifier}
          onChange={(e) => setIdentifier(e.target.value)}
        />
        <TextField
          label="Contraseña"
          type="password"
          autoComplete="current-password"
          required
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
        <div className="flex flex-wrap items-center justify-between gap-2.5 text-[0.86rem]">
          <Checkbox checked={remember} onChange={(e) => setRemember(e.target.checked)}>
            Recordarme
          </Checkbox>
          <button type="button" className={linkClass} onClick={() => setNotice('Te enviaríamos un email para restablecerla.')}>
            ¿Olvidaste tu contraseña?
          </button>
        </div>
        {notice && (
          <p role="status" className="text-[0.86rem] text-muted">
            {notice}
          </p>
        )}
        <button type="submit" className={submitClass} disabled={sending}>
          Entrar
        </button>
        <p className="text-center text-[0.88rem] text-muted">
          ¿No tienes cuenta?{' '}
          <Link to="/registro" className={linkClass}>
            Crea una gratis
          </Link>
        </p>
      </form>
    </AuthLayout>
  )
}

function loginErrors(err: unknown): string[] {
  if (err instanceof ApiError && err.status === 400) {
    const all = Object.values(err.fields).flat().filter((m): m is string => Boolean(m))
    if (all.length) return all
  }
  return ['No se ha podido iniciar sesión. Inténtalo de nuevo.']
}
