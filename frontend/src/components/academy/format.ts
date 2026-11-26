/** Número con signo, como en la maqueta: +1, 0, −1 (con el signo menos tipográfico). */
export function signed(n: number): string {
  if (n > 0) return `+${n}`
  if (n < 0) return `−${Math.abs(n)}`
  return '0'
}

/** Valor Hi-Lo de una carta por su rango: 2–6 suman, 7–9 no cuentan, 10–A restan. */
export function hiloValue(rank: string): number {
  if (['2', '3', '4', '5', '6'].includes(rank)) return 1
  if (['7', '8', '9'].includes(rank)) return 0
  return -1
}
