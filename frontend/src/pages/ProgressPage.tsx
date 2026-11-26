import { api } from '../api/client'
import { PageHeader } from '../components/PageHeader'
import { PillarStatusCard } from '../components/PillarStatusCard'

export function ProgressPage() {
  return (
    <>
      <PageHeader eyebrow="Pilar 04" title="Progresar" intro="Tus estadísticas, errores y evolución." />
      <PillarStatusCard fetcher={api.progress.status} />
    </>
  )
}
