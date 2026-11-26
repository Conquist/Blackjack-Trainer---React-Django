import { api } from '../api/client'
import { PageHeader } from '../components/PageHeader'
import { useApi } from '../hooks/useApi'
import type { TableRules } from '../api/types'

const yesNo = (v: boolean) => (v ? 'Sí' : 'No')

function rulesRows(r: TableRules): [string, string][] {
  return [
    ['Barajas', String(r.decks)],
    ['La banca con 17 blando', r.dealer_hits_soft_17 ? 'Pide (H17)' : 'Se planta (S17)'],
    ['Pago del blackjack', r.blackjack_payout],
    ['Doblar tras separar', yesNo(r.double_after_split)],
    ['Rendición', yesNo(r.surrender)],
    ['Separaciones máximas', String(r.max_splits)],
    ['Penetración', `${Math.round(r.penetration * 100)} %`],
    ['Apuesta', `${r.min_bet} – ${r.max_bet} fichas`],
  ]
}

export function PlayPage() {
  const rules = useApi(api.game.defaultRules)

  return (
    <>
      <PageHeader eyebrow="Pilar 01" title="Jugar" intro="Mesa contra la banca. Estas son las reglas por defecto que devuelve la API." />
      <div className="panel max-w-xl">
        <p className="eyebrow">Reglas de la mesa</p>
        {rules.status === 'loading' && <p className="mt-2 text-muted">Cargando reglas…</p>}
        {rules.status === 'error' && <p className="mt-2 text-bad">{rules.error}</p>}
        {rules.status === 'success' && (
          <dl className="mt-3 divide-y divide-line">
            {rulesRows(rules.data).map(([k, v]) => (
              <div key={k} className="flex justify-between gap-4 py-2">
                <dt className="text-muted">{k}</dt>
                <dd className="num text-right">{v}</dd>
              </div>
            ))}
          </dl>
        )}
      </div>
    </>
  )
}
