import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ApiError } from '../api/client'
import type { ExperienceLevel, FieldErrors } from '../api/types'
import { useAuth } from '../auth/useAuth'
import { AuthLayout } from '../components/auth/AuthLayout'
import { Checkbox, FormAlert, TextField, linkClass, submitClass } from '../components/auth/fields'

const levels: { value: ExperienceLevel; label: string; hint: string }[] = [
  { value: 'none', label: 'Nada', hint: 'Empiezo por las reglas' },
  { value: 'basic', label: 'Sé jugar', hint: 'Quiero la estrategia' },
  { value: 'counter', label: 'Ya cuento', hint: 'Vengo a entrenar' },
]

const TERMS_ERROR = 'Debes tener 18 años o más y aceptar los términos de uso.'
/** Campos que se muestran junto a su input; el resto de errores va al aviso general. */
const INLINE_FIELDS = ['username', 'email', 'password']

export function RegisterPage() {
  const { register } = useAuth()
  const navigate = useNavigate()
  const [username, setUsername] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [level, setLevel] = useState<ExperienceLevel>('basic')
  const [acceptTerms, setAcceptTerms] = useState(false)
  const [errors, setErrors] = useState<FieldErrors>({})
  const [sending, setSending] = useState(false)

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    if (!acceptTerms) {
      setErrors({ accept_terms: [TERMS_ERROR] })
      return
    }
    setErrors({})
    setSending(true)
    try {
      await register({ username, email, password, experience_level: level, accept_terms: true })
      // La cuenta se crea inactiva: hay que abrir el enlace del email antes de entrar.
      navigate('/revisa-tu-correo', { state: { email } })
    } catch (err) {
      setErrors(
        err instanceof ApiError && err.status === 400
          ? err.fields
          : { non_field_errors: ['No se ha podido crear la cuenta. Inténtalo de nuevo.'] },
      )
      setSending(false)
    }
  }

  const general = Object.entries(errors)
    .filter(([field]) => !INLINE_FIELDS.includes(field))
    .flatMap(([, msgs]) => msgs ?? [])

  return (
    <AuthLayout title="Crea tu cuenta">
      <form onSubmit={onSubmit} className="grid gap-4" noValidate>
        <FormAlert messages={general} />
        <TextField
          label="Nombre de usuario"
          autoComplete="username"
          placeholder="ej. contador21"
          required
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          errors={errors.username}
        />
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
        <TextField
          label="Contraseña"
          type="password"
          autoComplete="new-password"
          required
          hint="Mínimo 8 caracteres."
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          errors={errors.password}
        />

        <fieldset className="grid gap-1.5">
          <legend className="mb-1.5 text-[0.85rem] font-semibold text-muted">¿Cuánto sabes de blackjack?</legend>
          <div className="grid gap-1.5 min-[821px]:grid-cols-3">
            {levels.map((l) => (
              <label
                key={l.value}
                className="grid cursor-pointer gap-0.5 rounded-card border border-line bg-bg p-2.5 text-[0.82rem] font-semibold has-checked:border-felt has-checked:shadow-[inset_0_0_0_1px_var(--color-felt)] has-focus-visible:outline-3 has-focus-visible:outline-gold"
              >
                <input
                  type="radio"
                  name="experience_level"
                  value={l.value}
                  checked={level === l.value}
                  onChange={() => setLevel(l.value)}
                  className="sr-only"
                />
                {l.label}
                <small className="font-normal text-muted">{l.hint}</small>
              </label>
            ))}
          </div>
          <small className="text-[0.78rem] text-muted">Solo sirve para recomendarte por dónde empezar.</small>
        </fieldset>

        <Checkbox checked={acceptTerms} onChange={(e) => setAcceptTerms(e.target.checked)}>
          Tengo 18 años o más y acepto los términos de uso.
        </Checkbox>
        <div className="flex items-center gap-2.5 rounded-card bg-bg px-3 py-2.5 text-[0.86rem]">
          <span className="size-3.5 flex-none rounded-full bg-chip shadow-[inset_0_0_0_3px_var(--color-bg),inset_0_0_0_4px_var(--color-chip)]" />
          Empiezas con 1.000 fichas virtuales.
        </div>
        <button type="submit" className={submitClass} disabled={sending}>
          Crear cuenta
        </button>
        <p className="text-center text-[0.88rem] text-muted">
          ¿Ya tienes cuenta?{' '}
          <Link to="/login" className={linkClass}>
            Inicia sesión
          </Link>
        </p>
      </form>
    </AuthLayout>
  )
}
