import type { GameAction, HiLoCount, RoundState, TableRules } from '../../api/types'
import { Card, CardBack } from '../Card'
import { arcText, countParts, parseCard, tableMessage } from './format'

const ACTIONS: [GameAction, string][] = [
  ['hit', 'Pedir'],
  ['stand', 'Plantarse'],
  ['double', 'Doblar'],
  ['split', 'Dividir'],
  ['surrender', 'Rendirse'],
]

const CHIPS: [number, string][] = [
  [5, '[--c:#6b7280]'],
  [25, '[--c:#c0392b]'],
  [50, '[--c:#1f6f50]'],
  [100, '[--c:#1e1e1e]'],
]

function Cards({ cards }: { cards: (string | null)[] }) {
  return (
    <div className="flex gap-2">
      {cards.map((code, i) => (code ? <Card key={i} {...parseCard(code)} /> : <CardBack key={i} label="Carta oculta" />))}
    </div>
  )
}

function Total({ value }: { value: number }) {
  return (
    <span aria-label="Total" className="num rounded-full bg-black/35 px-2.5 py-0.5 text-[0.85rem]">
      {value}
    </span>
  )
}

function CountHud({ count }: { count: HiLoCount }) {
  const { rc, tc } = countParts(count)
  return (
    <div
      aria-label="Conteo Hi-Lo"
      className="absolute top-3.5 right-3.5 rounded-lg bg-black/35 px-2.5 py-1.5 text-right font-mono text-[0.78rem]"
    >
      RC <b>{rc}</b>
      <br />
      TC <b>{tc}</b>
    </div>
  )
}

const tableButton =
  'btn min-w-24 bg-surface-2 text-felt-ink hover:bg-[#2b4250] disabled:cursor-not-allowed disabled:opacity-40 disabled:hover:bg-surface-2'

interface TableProps {
  rules: TableRules
  round: RoundState | null
  bet: number
  busy: boolean
  error: string | null
  /** Corrección de la última jugada, si la hay. */
  feedback: string | null
  /** Conteo Hi-Lo; `null` si la ayuda está desactivada. */
  count: HiLoCount | null
  onChip: (value: number) => void
  onClearBet: () => void
  onDeal: () => void
  onAction: (action: GameAction) => void
}

/** Tapete de la mesa: banca, manos del jugador, apuesta, acciones y fichas (según la maqueta). */
export function Table({ rules, round, bet, busy, error, feedback, count, onChip, onClearBet, onDeal, onAction }: TableProps) {
  const inProgress = round?.status === 'in_progress'
  const legal = new Set(round?.legal_actions ?? [])
  const can = (a: GameAction) => !busy && legal.has(a)
  const belowMin = bet > 0 && bet < rules.min_bet

  return (
    <div className="relative grid justify-items-center gap-6 rounded-[22px_22px_120px_120px/22px_22px_60px_60px] bg-[radial-gradient(130%_100%_at_50%_-10%,var(--color-table),var(--color-table-deep))] px-6 pt-7 pb-10 text-felt-ink shadow-[inset_0_0_0_1px_var(--color-line)]">
      {count && <CountHud count={count} />}
      <section aria-label="Banca" className="grid min-h-40 justify-items-center gap-2.5">
        <p className="eyebrow text-felt-ink/70">Banca</p>
        {round && (
          <>
            <Cards cards={round.dealer.cards} />
            <Total value={round.dealer.total} />
          </>
        )}
      </section>

      <p className="text-center font-display text-[0.78rem] tracking-[0.18em] uppercase opacity-65">{arcText(rules)}</p>

      <section aria-label="Tu mano" className="grid min-h-40 justify-items-center gap-2.5">
        <div className="flex flex-wrap justify-center gap-6">
          {round?.hands.map((h, i) => {
            const active = inProgress && round.active_hand === i
            return (
              <div
                key={i}
                role="group"
                aria-label={`Mano ${i + 1}`}
                aria-current={active ? 'true' : undefined}
                className={`grid justify-items-center gap-2.5 rounded-xl p-2 ${active && round.hands.length > 1 ? 'ring-2 ring-felt/60' : ''}`}
              >
                <Cards cards={h.cards} />
                <Total value={h.total} />
              </div>
            )
          })}
        </div>
        <p className="eyebrow text-felt-ink/70">Tu mano</p>
      </section>

      <div
        aria-label="Apuesta"
        className="num grid size-18 place-items-center rounded-full border-2 border-dashed border-felt-ink/50 font-bold"
      >
        {bet}
      </div>

      {round?.phase === 'insurance' && (
        <div className="flex flex-wrap justify-center gap-2">
          <button type="button" className={tableButton} disabled={!can('insurance')} onClick={() => onAction('insurance')}>
            Tomar seguro
          </button>
          <button type="button" className={tableButton} disabled={!can('no_insurance')} onClick={() => onAction('no_insurance')}>
            Sin seguro
          </button>
        </div>
      )}

      <div className="flex flex-wrap justify-center gap-2">
        {ACTIONS.filter(([action]) => action !== 'surrender' || rules.surrender !== 'none').map(([action, label]) => (
          <button key={action} type="button" className={tableButton} disabled={!can(action)} onClick={() => onAction(action)}>
            {label}
          </button>
        ))}
      </div>

      <div role="status" className="grid min-h-12 max-w-[460px] gap-1 rounded-[10px] bg-black/28 px-3.5 py-2.5 text-center text-[0.92rem]">
        {feedback && <p className={feedback.startsWith('✓') ? 'text-good' : feedback.startsWith('✗') ? 'text-bad' : ''}>{feedback}</p>}
        <p>{tableMessage(round)}</p>
      </div>
      {error && (
        <p role="alert" className="text-center text-bad">
          {error}
        </p>
      )}

      <div className="flex flex-wrap items-center justify-center gap-2.5">
        {CHIPS.map(([value, color]) => (
          <button
            key={value}
            type="button"
            aria-label={`Ficha de ${value}`}
            disabled={inProgress || busy}
            onClick={() => onChip(value)}
            className={`num size-13 rounded-full text-[0.8rem] font-bold bg-(--c) text-white shadow-[inset_0_0_0_4px_rgba(255,255,255,.85),inset_0_0_0_7px_var(--c),0_2px_4px_rgba(0,0,0,.3)] disabled:opacity-50 ${color}`}
          >
            {value}
          </button>
        ))}
      </div>
      <div className="flex flex-wrap justify-center gap-2">
        <button type="button" className={tableButton} disabled={inProgress || busy || bet === 0} onClick={onClearBet}>
          Borrar apuesta
        </button>
        <button
          type="button"
          className="btn-primary min-w-24 disabled:opacity-50"
          disabled={inProgress || busy || bet === 0 || belowMin}
          onClick={onDeal}
        >
          Repartir
        </button>
      </div>
      {belowMin && !inProgress && (
        <p className="text-center text-[0.85rem] text-warn">La apuesta mínima es de {rules.min_bet} fichas.</p>
      )}
    </div>
  )
}
