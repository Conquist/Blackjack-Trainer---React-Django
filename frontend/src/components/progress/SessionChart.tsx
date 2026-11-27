import { useEffect, useRef, useState } from 'react'
import type { ChartScale } from './scales'

export interface ChartPoint {
  value: number
  /** Fecha corta del eje: solo se escribe cuando cambia respecto al punto anterior. */
  date: string
  /** Detalle del punto (al pasar el ratón y para lectores de pantalla). */
  title: string
}

/** Ancho si aún no se ha medido (y en los tests, sin ResizeObserver). */
const DEFAULT_WIDTH = 520
const MIN_WIDTH = 260
const H = 220
const L = 48
const R = 20
const T = 26
const B = 30
/** Separación mínima entre dos fechas del eje para que no se monten. */
const DATE_GAP = 46

/** Ancho real del <svg>: así los textos miden siempre 11 px, también en el móvil. */
function useWidth() {
  const ref = useRef<SVGSVGElement>(null)
  const [width, setWidth] = useState(DEFAULT_WIDTH)
  useEffect(() => {
    const el = ref.current
    if (!el || typeof ResizeObserver === 'undefined') return
    const observer = new ResizeObserver(([entry]) => setWidth(Math.max(MIN_WIDTH, Math.round(entry.contentRect.width))))
    observer.observe(el)
    return () => observer.disconnect()
  }, [])
  return [ref, width] as const
}

/** Gráfica de línea de la maqueta: un punto por tanda y el último resaltado con su valor. */
export function SessionChart({ points, label, scale }: { points: ChartPoint[]; label: string; scale: ChartScale }) {
  const [ref, W] = useWidth()
  const n = points.length
  const x = (i: number) => (n === 1 ? (L + W - R) / 2 : L + (i * (W - L - R)) / (n - 1))
  const y = (v: number) => T + ((scale.max - Math.min(v, scale.max)) * (H - T - B)) / scale.max
  const line = points.map((p, i) => `${x(i)},${y(p.value)}`).join(' ')
  const last = points[n - 1]
  // Fechas del eje: solo cuando cambia el día y si hay sitio desde la última escrita.
  const dates: number[] = []
  points.forEach((p, i) => {
    const prev = dates[dates.length - 1]
    if (p.date !== points[i - 1]?.date && (prev === undefined || x(i) - x(prev) >= DATE_GAP)) dates.push(i)
  })
  // La fecha de la última tanda sale siempre, aunque haya que quitar alguna de antes.
  if (n > 1 && last.date !== points[n - 2].date && dates[dates.length - 1] !== n - 1) {
    while (dates.length > 1 && x(n - 1) - x(dates[dates.length - 1]) < DATE_GAP) dates.pop()
    dates.push(n - 1)
  }

  return (
    <svg ref={ref} viewBox={`0 0 ${W} ${H}`} role="img" aria-label={label} className="h-auto w-full">
      {scale.ticks.map((t) => (
        <g key={t}>
          <line x1={L} x2={W - R} y1={y(t)} y2={y(t)} className="stroke-line" />
          <text x={L - 8} y={y(t) + 4} textAnchor="end" className="fill-muted font-mono text-[11px]">
            {scale.format(t)}
          </text>
        </g>
      ))}
      {dates.map((i) => (
        <text key={i} x={x(i)} y={H - 8} textAnchor="middle" className="fill-muted font-mono text-[11px]">
          {points[i].date}
        </text>
      ))}
      {n > 1 && (
        <>
          <polygon points={`${x(0)},${y(0)} ${line} ${x(n - 1)},${y(0)}`} className="fill-felt opacity-15" />
          <polyline points={line} strokeWidth={2.5} className="fill-none stroke-felt" />
        </>
      )}
      {/* Cada punto es un <svg> con su <title>: el tooltip abarca también un área invisible más grande. */}
      {points.map((p, i) => (
        <svg key={i} x={x(i)} y={y(p.value)} overflow="visible">
          <title>{p.title}</title>
          <circle r={12} className="fill-transparent" />
          {i === n - 1 ? (
            <circle r={6} strokeWidth={2} className="fill-gold stroke-surface" />
          ) : (
            <circle r={3.5} className="fill-felt" />
          )}
        </svg>
      ))}
      <text
        x={x(n - 1) - 10}
        y={y(last.value) - 12}
        textAnchor="end"
        className="fill-ink font-mono text-[11px] font-bold"
      >
        {scale.format(last.value)}
      </text>
    </svg>
  )
}
