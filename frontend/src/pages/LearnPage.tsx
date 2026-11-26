import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { api } from '../api/client'
import type { LevelIndex as Level } from '../api/types'
import { LessonView } from '../components/academy/LessonView'
import { LevelIndex } from '../components/academy/LevelIndex'
import { PageHeader } from '../components/PageHeader'
import { useApi } from '../hooks/useApi'

/** Academia: índice de niveles a la izquierda y lección a la derecha (arriba y abajo en móvil). */
export function LearnPage() {
  const { slug } = useParams()
  const index = useApi(api.academy.levels)

  return (
    <>
      <PageHeader
        eyebrow="Aprender"
        title="Academia"
        intro="Siete niveles, de las reglas al conteo de cartas. Puedes leer cualquier lección cuando quieras y en el orden que prefieras."
      />
      {index.status === 'loading' && <p className="text-muted">Cargando la academia…</p>}
      {index.status === 'error' && (
        <p role="alert" className="panel text-bad">
          {index.error}
        </p>
      )}
      {index.status === 'success' && <Academy levels={index.data} slug={slug} />}
    </>
  )
}

function Academy({ levels, slug }: { levels: Level[]; slug: string | undefined }) {
  // Sin slug se abre la primera lección de la academia.
  const currentSlug = slug ?? levels.flatMap((lv) => lv.lessons)[0]?.slug

  // Al cambiar de lección (índice o anterior/siguiente) se lleva la vista a la lección; al entrar, no.
  // En móvil el índice va encima y sin esto el cambio no se vería.
  const [firstSlug] = useState(currentSlug)
  const [navigated, setNavigated] = useState(false)
  if (!navigated && currentSlug !== firstSlug) setNavigated(true)

  if (!currentSlug) return <p className="panel text-muted">Todavía no hay lecciones.</p>

  return (
    <div className="grid items-start gap-5 min-[900px]:grid-cols-[300px_minmax(0,1fr)]">
      <LevelIndex levels={levels} currentSlug={currentSlug} />
      <LessonView key={currentSlug} slug={currentSlug} scrollIntoView={navigated} />
    </div>
  )
}
