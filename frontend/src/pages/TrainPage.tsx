import { api } from '../api/client'
import { PageHeader } from '../components/PageHeader'
import { PillarStatusCard } from '../components/PillarStatusCard'

export function TrainPage() {
  return (
    <>
      <PageHeader eyebrow="Pilar 03" title="Entrenar" intro="Ejercicios interactivos de Hi-Lo, Running Count, True Count y velocidad." />
      <PillarStatusCard fetcher={api.training.status} />
    </>
  )
}
