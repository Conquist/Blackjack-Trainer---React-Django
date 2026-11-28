import { signedChips } from './format'
import { balanceScale, toneSegments, type Tone } from './balanceScale'
import { useWidth } from './useWidth'

export interface BalanceChartPoint {
  /** Resultado acumulado tras la mano, en fichas. */
  value: number
  /** Detalle del punto (al pasar el ratón y para lectores de pantalla). */
  title: string
}

const H = 220
const L = 52
const R = 20
const T = 26
const B = 30

const TONE_CLASS: Record<Tone, string> = { gain: 'stroke-good', loss: 'stroke-bad' }
const DOT_CLASS: Record<Tone, string> = { gain: 'fill-good', loss: 'fill-bad' }

/**
 * Resultado acumulado mano a mano desde la recarga. La línea sale del 0 (el momento de recargar) y
 * cada mano es un punto; la línea del 0 separa las ganancias (verde) de las pérdidas (rojo).
 */
export function BalanceChart({ points, label, startLabel }: { points: BalanceChartPoint[]; label: string; startLabel: string }) {
  const [ref, W] = useWidth()
  const values = [0, ...points.map((p) => p.value)]
  const n = values.length
  const { min, max, ticks } = balanceScale(values)
  const x = (i: number) => L + (i * (W - L - R)) / (n - 1)
  const y = (v: number) => T + ((max - v) * (H - T - B)) / (max - min)
  const last = points[points.length - 1]
  const tone = (v: number): Tone => (v < 0 ? 'loss' : 'gain')

  return (
    <svg ref={ref} viewBox={`0 0 ${W} ${H}`} role="img" aria-label={label} className="h-auto w-full">
      {ticks.map((t) => (
        <g key={t}>
          <line x1={L} x2={W - R} y1={y(t)} y2={y(t)} className={t === 0 ? 'stroke-muted' : 'stroke-line'} />
          <text x={L - 8} y={y(t) + 4} textAnchor="end" className="fill-muted font-mono text-[11px]">
            {signedChips(t)}
          </text>
        </g>
      ))}
      <text x={x(0)} y={H - 8} textAnchor="start" className="fill-muted font-mono text-[11px]">
        {startLabel}
      </text>
      <text x={x(n - 1)} y={H - 8} textAnchor="end" className="fill-muted font-mono text-[11px]">
        Mano {points.length}
      </text>
      {toneSegments(values).map((s, i) => (
        <polyline
          key={i}
          data-tone={s.tone}
          points={s.points.map(([i, v]) => `${x(i)},${y(v)}`).join(' ')}
          strokeWidth={2.5}
          strokeLinejoin="round"
          className={`fill-none ${TONE_CLASS[s.tone]}`}
        />
      ))}
      {points.map((p, i) => (
        <svg key={i} x={x(i + 1)} y={y(p.value)} overflow="visible">
          <title>{p.title}</title>
          <circle r={12} className="fill-transparent" />
          {i === points.length - 1 ? (
            <circle r={6} strokeWidth={2} className={`${DOT_CLASS[tone(p.value)]} stroke-surface`} />
          ) : (
            n <= 60 && <circle r={3.5} className={DOT_CLASS[tone(p.value)]} />
          )}
        </svg>
      ))}
      <text
        x={x(n - 1) - 10}
        y={y(last.value) + (last.value < 0 ? 22 : -12)}
        textAnchor="end"
        className="fill-ink font-mono text-[11px] font-bold"
      >
        {signedChips(last.value)}
      </text>
    </svg>
  )
}
