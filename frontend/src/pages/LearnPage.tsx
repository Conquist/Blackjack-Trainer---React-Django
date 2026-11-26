import { api } from '../api/client'
import { PageHeader } from '../components/PageHeader'
import { PillarStatusCard } from '../components/PillarStatusCard'

export function LearnPage() {
  return (
    <>
      <PageHeader eyebrow="Pilar 02" title="Aprender" intro="Academia estructurada por niveles, desde las reglas hasta el conteo de cartas." />
      <PillarStatusCard fetcher={api.academy.status} />
    </>
  )
}
