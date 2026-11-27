import { useId, type ReactNode } from 'react'
import { Link } from 'react-router-dom'

/** Un dato destacado: etiqueta, valor grande y detalle, como los KPI de la maqueta. */
export function Kpi({ label, value, detail }: { label: string; value: string; detail: string }) {
  const id = useId()
  return (
    <div role="group" aria-labelledby={id} className="grid content-start gap-1">
      <span id={id} className="eyebrow">
        {label}
      </span>
      <b className="num text-[1.9rem] leading-tight font-bold">{value}</b>
      <span className="text-[0.82rem] text-muted">{detail}</span>
    </div>
  )
}

/**
 * Sección de un ejercicio: sus datos destacados y la gráfica de sus últimas tandas. Si aún no
 * tiene intentos, invita a ir a Entrenar.
 */
export function ExerciseSection({
  title,
  intro,
  empty,
  kpis,
  chartTitle,
  chart,
}: {
  title: string
  intro: string
  empty: boolean
  kpis: ReactNode
  chartTitle: string
  chart: ReactNode
}) {
  const id = useId()
  return (
    <section aria-labelledby={id} className="panel grid gap-5">
      <div className="grid gap-1">
        <h2 id={id} className="text-[1.25rem] font-bold">
          {title}
        </h2>
        <p className="text-[0.9rem] text-muted">{intro}</p>
      </div>
      {empty ? (
        <div className="flex flex-wrap items-center gap-4">
          <p className="text-muted">Aún no has hecho este ejercicio.</p>
          <Link to="/entrenar" className="btn-ghost">
            Ir a Entrenar
          </Link>
        </div>
      ) : (
        <div className="grid items-start gap-6 min-[900px]:grid-cols-[minmax(0,1fr)_minmax(0,1.5fr)]">
          <div className="grid grid-cols-[repeat(auto-fit,minmax(5.5rem,1fr))] gap-4">{kpis}</div>
          <div className="grid min-w-0 gap-3">
            <h3 className="font-bold">{chartTitle}</h3>
            {chart}
          </div>
        </div>
      )}
    </section>
  )
}
