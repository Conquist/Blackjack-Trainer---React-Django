import { useEffect, useState } from 'react'
import { api, ApiError } from '../api/client'
import type { GameAction, GameSessionState, RoundState, RulesPayload } from '../api/types'
import { useAuth } from '../auth/useAuth'
import { PageHeader } from '../components/PageHeader'
import { decisionMessage } from '../components/play/format'
import { HelpsPanel } from '../components/play/HelpsPanel'
import { loadHelps, saveHelps, type Helps } from '../components/play/helps'
import { RulesPanel } from '../components/play/RulesPanel'
import { Table } from '../components/play/Table'

const errorText = (e: unknown) => (e instanceof ApiError ? e.message : 'No se ha podido conectar con la mesa.')

export function PlayPage() {
  const { setBalance } = useAuth()
  const [session, setSession] = useState<GameSessionState | null>(null)
  const [round, setRound] = useState<RoundState | null>(null)
  const [bet, setBet] = useState(0)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [helps, setHelps] = useState<Helps>(loadHelps)

  useEffect(() => {
    let active = true
    api.game
      .current()
      .then((s) => {
        if (!active) return
        setSession(s)
        setRound(s.round)
      })
      .catch((e) => active && setError(errorText(e)))
    return () => {
      active = false
    }
  }, [])

  /** Lanza una llamada a la mesa y aplica la ronda que devuelve (con el saldo nuevo). */
  const run = async (call: () => Promise<RoundState>) => {
    setBusy(true)
    setError(null)
    try {
      const next = await call()
      setRound(next)
      setBalance(next.balance)
    } catch (e) {
      setError(errorText(e))
    } finally {
      setBusy(false)
    }
  }

  const saveRules = async (rules: RulesPayload) => {
    setBusy(true)
    setError(null)
    try {
      const s = await api.game.newSession(rules)
      setSession(s)
      setRound(s.round)
      return true
    } catch (e) {
      setError(errorText(e))
      return false
    } finally {
      setBusy(false)
    }
  }

  const changeHelps = (next: Helps) => {
    setHelps(next)
    saveHelps(next)
  }

  const inProgress = round?.status === 'in_progress'
  const feedback = round?.decision ? decisionMessage(round.decision, helps.correction) : null
  const count = round?.count ?? session?.count ?? null

  return (
    <>
      <PageHeader
        eyebrow="Jugar"
        title="Mesa"
        intro="Elige tu apuesta y decide. Si activas la ayuda, te diremos qué indica la estrategia básica después de cada jugada."
      />
      {!session ? (
        error ? <p role="alert" className="text-bad">{error}</p> : <p className="text-muted">Preparando la mesa…</p>
      ) : (
        <div className="grid items-start gap-5 min-[900px]:grid-cols-[minmax(0,1fr)_280px]">
          <Table
            rules={session.rules}
            round={round}
            bet={bet}
            busy={busy}
            error={error}
            feedback={feedback}
            count={helps.count ? count : null}
            onChip={(v) => setBet((b) => Math.min(b + v, session.rules.max_bet))}
            onClearBet={() => setBet(0)}
            onDeal={() => run(() => api.game.deal(session.id, bet))}
            onAction={(action: GameAction) => round && run(() => api.game.act(round.id, action))}
          />
          <aside className="grid gap-4">
            <RulesPanel rules={session.rules} locked={inProgress} busy={busy} onSave={saveRules} />
            <HelpsPanel helps={helps} onChange={changeHelps} />
          </aside>
        </div>
      )}
    </>
  )
}
