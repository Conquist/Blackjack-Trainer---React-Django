import { useApi } from '../hooks/useApi'
import type { PillarStatus } from '../api/types'

/** Muestra el estado que devuelve el endpoint del pilar. Sirve para comprobar la conexión con Django. */
export function PillarStatusCard({ fetcher }: { fetcher: () => Promise<PillarStatus> }) {
  const state = useApi(fetcher)

  return (
    <div className="panel">
      <p className="eyebrow">Respuesta de la API</p>
      {state.status === 'loading' && <p className="mt-2 text-muted">Cargando…</p>}
      {state.status === 'error' && <p className="mt-2 text-bad">{state.error}</p>}
      {state.status === 'success' && (
        <>
          <p className="mt-2">{state.data.description}</p>
          <p className="mt-3 text-sm text-warn">En construcción</p>
        </>
      )}
    </div>
  )
}
