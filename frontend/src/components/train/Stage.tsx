import type { ReactNode } from 'react'

/** Tapete del ejercicio (`.stage` de la maqueta). */
export function Stage({ counter, children }: { counter: string; children: ReactNode }) {
  return (
    <section
      aria-label="Ejercicio"
      className="grid min-h-[280px] place-items-center content-center gap-4 rounded-2xl bg-[radial-gradient(130%_100%_at_50%_0%,var(--color-table),var(--color-table-deep))] p-7 text-center text-felt-ink shadow-[inset_0_0_0_1px_var(--color-line)]"
    >
      <p className="num text-[0.82rem] opacity-80">{counter}</p>
      {children}
    </section>
  )
}

/** Campo para escribir un conteo y comprobarlo. */
export function CountForm(props: {
  label: string
  placeholder: string
  value: string
  busy: boolean
  onChange: (value: string) => void
  onSubmit: () => void
}) {
  return (
    <form
      className="flex flex-wrap justify-center gap-2"
      onSubmit={(e) => {
        e.preventDefault()
        props.onSubmit()
      }}
    >
      <input
        aria-label={props.label}
        placeholder={props.placeholder}
        inputMode="numeric"
        autoComplete="off"
        autoFocus
        value={props.value}
        onChange={(e) => props.onChange(e.target.value)}
        className="w-[110px] rounded-card border border-[rgba(234,243,238,.4)] bg-black/25 p-[9px] text-center font-mono text-[1.2rem] font-bold text-felt-ink"
      />
      <button type="submit" className="btn-primary" disabled={props.busy}>
        Comprobar
      </button>
    </form>
  )
}

/** Corrección, error y marcador de la sesión, bajo el ejercicio. */
export function Outcome({
  feedback,
  correct,
  error,
  score,
}: {
  feedback: string | null
  correct: boolean
  error: string | null
  score: { correct: number; total: number }
}) {
  return (
    <>
      {feedback && (
        <p role="status" className={`max-w-[46ch] font-semibold ${correct ? 'text-good' : 'text-felt-ink'}`}>
          {feedback}
        </p>
      )}
      {error && (
        <p role="alert" className="text-bad">
          {error}
        </p>
      )}
      {score.total > 0 && (
        <p className="num text-[0.82rem] opacity-80">{`Esta sesión: ${score.correct} de ${score.total} aciertos`}</p>
      )}
    </>
  )
}
