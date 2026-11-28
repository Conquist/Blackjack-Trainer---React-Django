import { useState, type FormEvent } from 'react'
import type { RulesPayload, SurrenderMode, TableRules } from '../../api/types'
import { rulesRows } from './format'

const field = 'mt-1 w-full rounded-card border border-line bg-bg px-3 py-2'

function RulesForm({
  rules,
  busy,
  onSave,
  onCancel,
}: {
  rules: TableRules
  busy: boolean
  onSave: (rules: RulesPayload) => void
  onCancel: () => void
}) {
  const [decks, setDecks] = useState(rules.decks)
  const [h17, setH17] = useState(rules.dealer_hits_soft_17)
  const [payout, setPayout] = useState(rules.blackjack_payout)
  const [das, setDas] = useState(rules.double_after_split)
  const [surrender, setSurrender] = useState(rules.surrender)
  const [insurance, setInsurance] = useState(rules.insurance)

  const submit = (e: FormEvent) => {
    e.preventDefault()
    onSave({
      decks,
      dealer_hits_soft_17: h17,
      blackjack_payout: payout,
      double_after_split: das,
      surrender,
      insurance,
    })
  }

  return (
    <form onSubmit={submit} className="mt-3 grid gap-3 text-[0.9rem]">
      <label>
        <span className="text-muted">Barajas</span>
        <select className={field} value={decks} onChange={(e) => setDecks(Number(e.target.value))}>
          {[1, 2, 3, 4, 5, 6, 7, 8].map((n) => (
            <option key={n} value={n}>
              {n}
            </option>
          ))}
        </select>
      </label>
      <label>
        <span className="text-muted">La banca con soft 17</span>
        <select className={field} value={h17 ? 'h17' : 's17'} onChange={(e) => setH17(e.target.value === 'h17')}>
          <option value="s17">Se planta (S17)</option>
          <option value="h17">Pide (H17)</option>
        </select>
      </label>
      <label>
        <span className="text-muted">Pago del blackjack</span>
        <select
          className={field}
          value={payout}
          onChange={(e) => setPayout(e.target.value as TableRules['blackjack_payout'])}
        >
          <option value="3:2">3:2</option>
          <option value="6:5">6:5</option>
        </select>
      </label>
      <label>
        <span className="text-muted">Rendición</span>
        <select className={field} value={surrender} onChange={(e) => setSurrender(e.target.value as SurrenderMode)}>
          <option value="none">Sin rendición</option>
          <option value="early">Rendición temprana</option>
          <option value="late">Rendición tardía</option>
        </select>
      </label>
      {(
        [
          ['Doblar tras dividir', das, setDas],
          ['Seguro', insurance, setInsurance],
        ] as const
      ).map(([label, value, set]) => (
        <label key={label} className="flex items-center justify-between gap-3">
          {label}
          <input type="checkbox" className="size-4 accent-felt" checked={value} onChange={(e) => set(e.target.checked)} />
        </label>
      ))}
      <div className="mt-1 flex gap-2">
        <button type="submit" className="btn-primary flex-1" disabled={busy}>
          Guardar reglas
        </button>
        <button type="button" className="btn-ghost" onClick={onCancel}>
          Cancelar
        </button>
      </div>
    </form>
  )
}

interface RulesPanelProps {
  rules: TableRules
  /** No se cambian las reglas a mitad de ronda. */
  locked: boolean
  busy: boolean
  onSave: (rules: RulesPayload) => Promise<boolean>
}

/** Reglas de la partida. «Cambiar reglas» empieza una partida nueva con las elegidas. */
export function RulesPanel({ rules, locked, busy, onSave }: RulesPanelProps) {
  const [editing, setEditing] = useState(false)

  const save = async (next: RulesPayload) => {
    if (await onSave(next)) setEditing(false)
  }

  return (
    <section aria-labelledby="rules-title" className="panel">
      <h3 id="rules-title" className="text-lg font-bold">
        Reglas de la mesa
      </h3>
      {editing ? (
        <RulesForm rules={rules} busy={busy} onSave={save} onCancel={() => setEditing(false)} />
      ) : (
        <>
          <dl className="mt-3 grid grid-cols-[1fr_auto] gap-x-3 gap-y-2 text-[0.9rem]">
            {rulesRows(rules).map(([k, v]) => (
              <div key={k} className="contents">
                <dt className="text-muted">{k}</dt>
                <dd className="text-right font-semibold">{v}</dd>
              </div>
            ))}
          </dl>
          <button
            type="button"
            className="btn-ghost mt-4 w-full disabled:opacity-50"
            disabled={locked}
            title={locked ? 'Termina la ronda para cambiar las reglas' : undefined}
            onClick={() => setEditing(true)}
          >
            Cambiar reglas
          </button>
        </>
      )}
    </section>
  )
}
