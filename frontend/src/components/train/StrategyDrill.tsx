import { useRef, useState } from 'react'
import type { GameAction, StrategyPrompt, StrategySettings, TrainingAttempt } from '../../api/types'
import { Card, CardBack } from '../Card'
import { decisionMessage, parseCard } from '../play/format'
import { elapsed, errorText } from './format'
import { cardValue, handInfo, strategyPrompt } from './generators'
import { Outcome, Stage } from './Stage'
import { useTrainingSession } from './useTrainingSession'

const ACTIONS: [GameAction, string][] = [
  ['hit', 'Pedir'],
  ['stand', 'Plantarse'],
  ['double', 'Doblar'],
  ['split', 'Dividir'],
  ['surrender', 'Rendirse'],
]

const actionButton =
  'btn min-w-24 bg-surface-2 text-felt-ink hover:bg-[#2b4250] disabled:cursor-not-allowed disabled:opacity-40'

/** Estrategia básica: la mano y la carta de la banca; se decide con las reglas elegidas. */
export function StrategyDrill({ settings }: { settings: StrategySettings }) {
  const { submit, score } = useTrainingSession('basic_strategy', settings)
  const [prompt, setPrompt] = useState<StrategyPrompt | null>(null)
  const [chosen, setChosen] = useState<GameAction | null>(null)
  const [result, setResult] = useState<TrainingAttempt | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const askedAt = useRef(0)

  const start = () => {
    setPrompt(strategyPrompt())
    setChosen(null)
    setResult(null)
    setError(null)
    askedAt.current = performance.now()
  }

  const choose = async (action: GameAction) => {
    if (!prompt) return
    const response_ms = elapsed(askedAt.current)
    setBusy(true)
    setError(null)
    setChosen(action)
    try {
      setResult(await submit({ prompt, answer: action, response_ms }))
    } catch (e) {
      setError(errorText(e))
    } finally {
      setBusy(false)
    }
  }

  const hand = prompt ? handInfo(prompt.cards) : null
  const actions = ACTIONS.filter(
    ([a]) => (a !== 'split' || hand?.pair) && (a !== 'surrender' || settings.surrender !== 'none'),
  )

  let feedback: string | null = null
  if (prompt && hand && result && chosen) {
    feedback = decisionMessage(
      {
        action: chosen,
        correct_action: result.expected_answer as GameAction,
        is_correct: result.is_correct,
        player_total: hand.total,
        soft: hand.soft,
        pair: hand.pair,
        dealer_upcard: cardValue(prompt.dealer_upcard),
      },
      true,
    )
  }

  return (
    <Stage counter={prompt ? '¿Qué jugada toca?' : 'Pulsa empezar · tu mano contra la carta de la banca'}>
      {prompt ? (
        <div className="flex flex-wrap items-start justify-center gap-10">
          <div role="group" aria-label="Banca" className="grid justify-items-center gap-2">
            <p className="eyebrow text-felt-ink/70">Banca</p>
            <Card {...parseCard(prompt.dealer_upcard)} size="big" />
          </div>
          <div role="group" aria-label="Tu mano" className="grid justify-items-center gap-2">
            <p className="eyebrow text-felt-ink/70">Tu mano</p>
            <div className="flex gap-2">
              {prompt.cards.map((c, i) => (
                <Card key={i} {...parseCard(c)} size="big" />
              ))}
            </div>
          </div>
        </div>
      ) : (
        <CardBack size="big" />
      )}
      {prompt && !result && (
        <div role="group" aria-label="Jugadas" className="flex flex-wrap justify-center gap-2">
          {actions.map(([action, label]) => (
            <button key={action} type="button" className={actionButton} disabled={busy} onClick={() => choose(action)}>
              {label}
            </button>
          ))}
        </div>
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
