/** Ayudas de la mesa y su almacenamiento en el navegador. */

export interface Helps {
  correction: boolean
  count: boolean
}

const STORAGE_KEY = 'bjt.helps'
export const DEFAULT_HELPS: Helps = { correction: true, count: false }

/** Ayudas guardadas en el navegador; si no hay o no son válidas, las de por defecto. */
export function loadHelps(): Helps {
  try {
    const saved: unknown = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? 'null')
    if (saved && typeof saved === 'object') {
      const { correction, count } = saved as Record<string, unknown>
      if (typeof correction === 'boolean' && typeof count === 'boolean') return { correction, count }
    }
  } catch {
    // JSON roto: se usan las de por defecto
  }
  return DEFAULT_HELPS
}

export function saveHelps(helps: Helps): void {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(helps))
}
