import { useId, type InputHTMLAttributes, type ReactNode } from 'react'

interface TextFieldProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string
  hint?: string
  errors?: string[]
}

/** Campo con etiqueta, ayuda y errores del backend enlazados con aria-describedby. */
export function TextField({ label, hint, errors, ...input }: TextFieldProps) {
  const id = useId()
  const hintId = `${id}-hint`
  const errorId = `${id}-error`
  const invalid = Boolean(errors?.length)
  const describedBy = [invalid && errorId, hint && hintId].filter(Boolean).join(' ') || undefined

  return (
    <div className="grid gap-1.5">
      <label htmlFor={id} className="text-[0.85rem] font-semibold text-muted">
        {label}
      </label>
      <input
        id={id}
        aria-invalid={invalid || undefined}
        aria-describedby={describedBy}
        className={`rounded-card border bg-bg px-3.5 py-3 text-ink focus:border-felt focus:shadow-[0_0_0_3px_rgba(31,224,106,.2)] focus:outline-none ${invalid ? 'border-bad' : 'border-line'}`}
        {...input}
      />
      {invalid && (
        <small id={errorId} className="text-[0.78rem] text-bad">
          {errors!.join(' ')}
        </small>
      )}
      {hint && (
        <small id={hintId} className="text-[0.78rem] text-muted">
          {hint}
        </small>
      )}
    </div>
  )
}

export function Checkbox({ children, ...input }: InputHTMLAttributes<HTMLInputElement> & { children: ReactNode }) {
  return (
    <label className="grid grid-cols-[18px_1fr] items-start gap-2.5 text-[0.86rem] text-muted">
      <input type="checkbox" className="mt-px size-[18px] accent-felt" {...input} />
      <span>{children}</span>
    </label>
  )
}

export function FormAlert({ messages }: { messages: string[] }) {
  if (!messages.length) return null
  return (
    <p role="alert" className="rounded-card border border-bad/40 bg-bad/10 px-3 py-2.5 text-[0.86rem] text-ink">
      {messages.join(' ')}
    </p>
  )
}

export const submitClass = 'btn-primary w-full py-[13px] disabled:opacity-60'
export const linkClass = 'font-semibold text-felt hover:underline'
