import { useId } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../api/client'
import type { BalanceSeries } from '../../api/types'
import { useApi } from '../../hooks/useApi'
import { BalanceChart } from './BalanceChart'
import { Kpi } from './ExerciseSection'
import { chips, plural, shortDate, signedChips } from './format'

const TITLE = 'Ganancias desde la última recarga'

function Content({ data }: { data: BalanceSeries }) {
  if (data.hands === 0) {
    return (
      <div className="flex flex-wrap items-center gap-4">
        <p className="text-muted">Aún no has jugado ninguna mano desde la última recarga.</p>
        <Link to="/jugar" className="btn-ghost">
          Ir a Jugar
        </Link>
      </div>
    )
  }
  const values = data.points.map((p) => Number(p.cumulative))
  const net = Number(data.net)
  const last = data.points[data.points.length - 1]
  const hands = plural(data.hands, 'mano', 'manos')
  return (
    <div className="grid items-start gap-6 min-[900px]:grid-cols-[minmax(0,1fr)_minmax(0,1.5fr)]">
      <div className="grid grid-cols-[repeat(auto-fit,minmax(5.5rem,1fr))] gap-4">
        <Kpi label="Resultado" value={signedChips(net)} detail={hands} />
        <Kpi
          label="Saldo"
          value={chips(Number(last.balance))}
          detail={`${data.since ? 'Al recargar' : 'Al empezar'}: ${chips(Number(data.start_balance))}`}
        />
      </div>
      <div className="grid min-w-0 gap-3">
        <h3 className="font-bold">Resultado acumulado por mano</h3>
        <BalanceChart
          label={`Resultado acumulado ${data.since ? 'desde la recarga' : 'desde que empezaste'}: de ${signedChips(values[0])} a ${signedChips(values[values.length - 1])} fichas en ${hands}`}
          startLabel={data.since ? 'Recarga' : 'Inicio'}
          points={data.points.map((p, i) => ({
            value: Number(p.cumulative),
            title: `Mano ${i + 1} · ${signedChips(Number(p.net))} · acumulado ${signedChips(Number(p.cumulative))} fichas (saldo ${chips(Number(p.balance))})`,
          }))}
        />
      </div>
    </div>
  )
}

/** Ganancias y pérdidas de la mesa desde la última recarga: resultado, saldo y la línea del acumulado. */
export function BalanceSection() {
  const id = useId()
  const state = useApi(api.progress.balance)
  const since =
    state.status === 'success' &&
    (state.data.since ? `Desde la recarga del ${shortDate(state.data.since)}` : 'Desde que empezaste a jugar')
  return (
    <section aria-labelledby={id} className="panel grid gap-5">
      <div className="grid gap-1">
        <h2 id={id} className="text-[1.25rem] font-bold">
          {TITLE}
        </h2>
        <p className="text-[0.9rem] text-muted">
          {since ? `${since}: lo que has ganado o perdido en la mesa, mano a mano.` : 'Lo que has ganado o perdido en la mesa, mano a mano.'}
        </p>
      </div>
      {state.status === 'loading' && <p className="text-muted">Cargando tus manos…</p>}
      {state.status === 'error' && (
        <p role="alert" className="text-bad">
          {state.error}
        </p>
      )}
      {state.status === 'success' && <Content data={state.data} />}
    </section>
  )
}
