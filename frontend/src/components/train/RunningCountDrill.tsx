import { useEffect, useRef, useState } from 'react'
import type { RunningCountSettings, TrainingAttempt } from '../../api/types'
import { Card, CardBack } from '../Card'
import { parseCard } from '../play/format'
import { COUNT_ERROR, elapsed, errorText, isCount, signed } from './format'
import { runningCountCards } from './generators'
import { CountForm, Outcome, Stage } from './Stage'
import { useTrainingSession } from './useTrainingSession'

type Phase = 'idle' | 'showing' | 'asking' | 'done'

/** Running Count: las cartas salen una a una al ritmo elegido y al final se escribe el conteo. */
export function RunningCountDrill({ settings }: { settings: RunningCountSettings }) {
  const { submit, score } = useTrainingSession('running_count', settings)
  const [phase, setPhase] = useState<Phase>('idle')
  const [cards, setCards] = useState<string[]>([])
  const [shown, setShown] = useState(0)
  const [answer, setAnswer] = useState('')
  const [result, setResult] = useState<TrainingAttempt | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const timer = useRef<number | undefined>(undefined)
  const askedAt = useRef(0)

  useEffect(() => () => window.clearInterval(timer.current), [])

  const start = () => {
    const sequence = runningCountCards(settings.cards)
    setCards(sequence)
    setShown(0)
    setPhase('showing')
    setAnswer('')
    setResult(null)
    setError(null)
    let i = 0
    window.clearInterval(timer.current)
    timer.current = window.setInterval(() => {
      i += 1
      if (i < sequence.length) {
        setShown(i)
        return
      }
      window.clearInterval(timer.current)
      askedAt.current = performance.now()
      setPhase('asking')
    }, settings.speed_ms)
  }

  const check = async () => {
    if (!isCount(answer)) {
      setError(COUNT_ERROR)
      return
    }
    const response_ms = elapsed(askedAt.current)
    setBusy(true)
    setError(null)
    try {
      setResult(await submit({ prompt: { cards }, answer: answer.trim(), response_ms }))
      setPhase('done')
    } catch (e) {
      setError(errorText(e))
    } finally {
      setBusy(false)
    }
  }

  const counter =
    phase === 'idle'
      ? `Pulsa empezar · ${settings.cards} cartas`
      : phase === 'showing'
        ? `Carta ${shown + 1} de ${cards.length}`
        : '¿Cuál es el Running Count?'

  let feedback: string | null = null
  if (result) {
    const expected = signed(Number(result.expected_answer))
    const sequence = cards.map((c) => parseCard(c).rank).join(' ')
    feedback = result.is_correct ? `✓ Correcto: ${expected}` : `✗ Era ${expected}. Secuencia: ${sequence}`
  }

  return (
    <Stage counter={counter}>
      <div className="grid min-h-[134px] place-items-center">
        {phase === 'showing' ? (
          <div key={shown} className="animate-deal motion-reduce:animate-none">
            <Card {...parseCard(cards[shown])} size="big" />
          </div>
        ) : (
          <CardBack size="big" />
        )}
      </div>
      {phase === 'asking' && (
        <CountForm
          label="Tu Running Count"
          placeholder="RC"
          value={answer}
          busy={busy}
          onChange={setAnswer}
          onSubmit={check}
        />
      )}
      <Outcome feedback={feedback} correct={!!result?.is_correct} error={error} score={score} />
      {(phase === 'idle' || phase === 'done') && (
        <button type="button" className="btn-primary" onClick={start}>
          {phase === 'idle' ? 'Empezar' : 'Otra ronda'}
        </button>
      )}
    </Stage>
  )
}
