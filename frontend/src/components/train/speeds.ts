import type { SpeedBand } from '../../api/types'

/**
 * Velocidades del Running Count: milisegundos entre carta y carta. Es la única fuente de estos
 * valores en el navegador: de aquí salen las opciones de Entrenar, el ajuste por defecto y las
 * etiquetas de Progresar. El servidor tiene las mismas en `apps/training/speeds.py`.
 */
export const SPEEDS = {
  slow: { name: 'Lenta', ms: 1600 },
  medium: { name: 'Media', ms: 1200 },
  fast: { name: 'Rápida', ms: 700 },
} as const satisfies Record<SpeedBand, { name: string; ms: number }>

/** De la más lenta a la más rápida. */
export const SPEED_LEVELS = Object.keys(SPEEDS) as SpeedBand[]

/** Milisegundos entre carta y carta en ese nivel. */
export const speedInterval = (level: SpeedBand): number => SPEEDS[level].ms

/** Nombre y segundos, como en los ajustes: "Media · 1,2 s". */
export const speedLabel = (level: SpeedBand) =>
  `${SPEEDS[level].name} · ${(speedInterval(level) / 1000).toLocaleString('es-ES')} s`
