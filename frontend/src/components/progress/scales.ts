import { seconds } from './format'

/** Eje vertical de una gráfica: valor máximo, marcas y cómo se escriben. */
export interface ChartScale {
  max: number
  ticks: number[]
  format: (v: number) => string
}

export const PERCENT_SCALE: ChartScale = { max: 100, ticks: [0, 25, 50, 75, 100], format: (v) => `${Math.round(v)}%` }

/** Escala de tiempo en segundos enteros, con cuatro tramos iguales por encima del valor más alto. */
export function timeScale(values: number[]): ChartScale {
  const step = Math.ceil(Math.max(1, Math.ceil(Math.max(...values) / 1000)) / 4) * 1000
  return { max: step * 4, ticks: [0, 1, 2, 3, 4].map((k) => k * step), format: seconds }
}
