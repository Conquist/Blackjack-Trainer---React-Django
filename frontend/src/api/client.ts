import type { HealthResponse, PillarStatus, TableRules } from './types'

const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000/api'

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, { headers: { Accept: 'application/json' } })
  if (!res.ok) throw new Error(`Error ${res.status} al llamar a ${path}`)
  return res.json() as Promise<T>
}

export const api = {
  health: () => get<HealthResponse>('/health/'),
  game: {
    defaultRules: () => get<TableRules>('/game/rules/'),
  },
  academy: { status: () => get<PillarStatus>('/academy/') },
  training: { status: () => get<PillarStatus>('/training/') },
  progress: { status: () => get<PillarStatus>('/progress/') },
}
