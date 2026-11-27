import { useRef, useState } from 'react'
import type { TrainingAttempt, TrueCountPrompt, TrueCountSettings } from '../../api/types'
import { COUNT_ERROR, decimal, elapsed, errorText, isCount, signed } from './format'
import { trueCountPrompt } from './generators'
import { CountForm, Outcome, Stage } from './Stage'
import { useTrainingSession } from './useTrainingSession'

/** True Count: Running Count entre las barajas que quedan, redondeado al entero más cercano. */
export function TrueCountDrill({ settings }: { settings: TrueCountSettings }) {
  const { submit, score } = useTrainingSession('true_count', settings)
  const [prompt, setPrompt] = useState<TrueCountPrompt | null>(null)
  const [answer, setAnswer] = useState('')
  const [result, setResult] = useState<TrainingAttempt | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const askedAt = useRef(0)

  const start = () => {
    setPrompt(trueCountPrompt(settings.decks))
    setAnswer('')
    setResult(null)
    setError(null)
    askedAt.current = performance.now()
  }

  const check = async () => {
    if (!prompt) return
    if (!isCount(answer)) {
      setError(COUNT_ERROR)
      return
    }
    const response_ms = elapsed(askedAt.current)
    setBusy(true)
    setError(null)
    try {
      setResult(await submit({ prompt, answer: answer.trim(), response_ms }))
    } catch (e) {
      setError(errorText(e))
    } finally {
      setBusy(false)
    }
  }

  let feedback: string | null = null
  if (prompt && result) {
    const { running_count: rc, decks_remaining: decks } = prompt
    const division = `${signed(rc)} ÷ ${decimal(decks)} = ${decimal(rc / decks)}`
    const expected = signed(Number(result.expected_answer))
    feedback = result.is_correct ? `✓ Correcto: ${expected} (${division})` : `✗ Era ${expected} (${division})`
  }

  return (
    <Stage counter={prompt ? '¿Cuál es el True Count?' : `Pulsa empezar · zapato de ${settings.decks} barajas`}>
      {prompt && (
        <>
          <dl className="grid grid-cols-2 gap-8">
            {(
              [
                ['Running Count', signed(prompt.running_count)],
                ['Barajas restantes', decimal(prompt.decks_remaining)],
              ] as const
            ).map(([label, value]) => (
              <div key={label} className="flex flex-col-reverse items-center gap-1">
                <dt className="text-[0.8rem] opacity-80">{label}</dt>
                <dd className="font-mono text-[2.4rem] leading-none font-bold">{value}</dd>
              </div>
            ))}
          </dl>
          {!result && (
            <>
              <CountForm
                label="Tu True Count"
                placeholder="TC"
                value={answer}
                busy={busy}
                onChange={setAnswer}
                onSubmit={check}
              />
              <p className="text-[0.82rem] opacity-80">Redondea al entero más cercano; los ,5, hacia fuera (+2,5 → +3).</p>
            </>
          )}
        </>
      )}
      <Outcome feedback={feedback} correct={!!result?.is_correct} error={error} score={score} />
      {(!prompt || result) && (
        <button type="button" className="btn-primary" onClick={start}>
          {prompt ? 'Siguiente' : 'Empezar'}
        </button>
      )}
    </Stage>
  )
}
