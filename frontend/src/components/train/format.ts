import { ApiError } from '../../api/client'

/** Conteo con signo, como en la mesa: "+3", "-2" y "0". */
export const signed = (n: number) => (n > 0 ? `+${n}` : String(n))

/** Número en español con hasta dos decimales: "2,5", "2,67". */
export const decimal = (n: number) => n.toLocaleString('es-ES', { maximumFractionDigits: 2 })

/** Lo que acepta el servidor como conteo: signo opcional y hasta tres cifras. */
export const isCount = (text: string) => /^[+\-−]?\d{1,3}$/.test(text.trim())

export const COUNT_ERROR = 'Escribe un número entero.'

export const errorText = (e: unknown) => (e instanceof ApiError ? e.message : 'No se ha podido guardar el intento.')

/** Milisegundos desde `since` (performance.now()). */
export const elapsed = (since: number) => Math.max(0, Math.round(performance.now() - since))
