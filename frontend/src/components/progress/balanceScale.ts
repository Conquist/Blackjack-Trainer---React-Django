/** Escala y tramos de color de la gráfica de ganancias (`BalanceChart`). */

export type Tone = 'gain' | 'loss'

/** Paso «redondo» (1, 2 o 5 por una potencia de 10) para unas cuatro marcas. */
function niceStep(range: number): number {
  const raw = range / 4
  const power = 10 ** Math.floor(Math.log10(raw))
  return [1, 2, 5, 10].map((m) => m * power).find((s) => s >= raw)!
}

/** Escala que siempre incluye el 0 y queda por encima y por debajo de todos los valores. */
export function balanceScale(values: number[]) {
  const lo = Math.min(0, ...values)
  const hi = Math.max(0, ...values)
  const step = niceStep(hi - lo || 1)
  const min = Math.floor(lo / step) * step
  const max = Math.max(Math.ceil(hi / step) * step, min + step)
  const ticks: number[] = []
  for (let t = min; t <= max + step / 2; t += step) ticks.push(Math.round(t / step) * step)
  return { min, max, ticks }
}

/**
 * Tramos de la línea con su color: verde por encima de 0 y rojo por debajo. Donde la línea cruza
 * el 0 se parte en el punto exacto del cruce. Un tramo justo sobre el 0 sigue el color del anterior.
 */
export function toneSegments(values: number[]): { tone: Tone; points: [number, number][] }[] {
  const segments: { tone: Tone; points: [number, number][] }[] = []
  const add = (tone: Tone, from: [number, number], to: [number, number]) => {
    const last = segments[segments.length - 1]
    if (last?.tone === tone) last.points.push(to)
    else segments.push({ tone, points: [from, to] })
  }
  for (let i = 1; i < values.length; i++) {
    const a = values[i - 1]
    const b = values[i]
    if ((a > 0 && b < 0) || (a < 0 && b > 0)) {
      const cross = i - 1 + a / (a - b)
      add(a > 0 ? 'gain' : 'loss', [i - 1, a], [cross, 0])
      add(b > 0 ? 'gain' : 'loss', [cross, 0], [i, b])
    } else {
      const mid = a + b
      const tone: Tone = mid > 0 ? 'gain' : mid < 0 ? 'loss' : (segments[segments.length - 1]?.tone ?? 'gain')
      add(tone, [i - 1, a], [i, b])
    }
  }
  return segments
}
