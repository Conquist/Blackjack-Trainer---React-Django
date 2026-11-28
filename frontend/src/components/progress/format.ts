/** Porcentaje entero, como en la maqueta: "67%". */
export const percent = (n: number) => `${Math.round(n)}%`

/** Milisegundos en segundos con hasta un decimal: "3,2 s", "3 s". */
export const seconds = (ms: number) => `${(ms / 1000).toLocaleString('es-ES', { maximumFractionDigits: 1 })} s`

/** Día y mes abreviado: "25 nov". */
export const shortDate = (iso: string) => new Date(iso).toLocaleDateString('es-ES', { day: 'numeric', month: 'short' })

export const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`

/** Nombre accesible de una gráfica: del primer valor al último. */
export function chartLabel(metric: string, values: string[]): string {
  return values.length === 1
    ? `${metric} en tu última tanda: ${values[0]}`
    : `${metric} en tus últimas tandas: de ${values[0]} a ${values[values.length - 1]}`
}

/** Fichas con hasta dos decimales: "1025", "12,5". */
export const chips = (n: number) => n.toLocaleString('es-ES', { maximumFractionDigits: 2 })

/** Fichas con signo (menos tipográfico): "+25", "−12,5", "0". */
export const signedChips = (n: number) => (n > 0 ? `+${chips(n)}` : n < 0 ? `−${chips(-n)}` : '0')
