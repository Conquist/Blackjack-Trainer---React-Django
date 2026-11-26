import { useEffect, useRef } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../api/client'
import { useApi } from '../../hooks/useApi'
import { Illustration } from './illustrations'
import { LessonQuiz } from './LessonQuiz'

/**
 * Lección completa. Se monta con `key={slug}`: al cambiar de lección se vuelve a pedir
 * y el test opcional empieza de cero.
 */
export function LessonView({ slug, scrollIntoView = false }: { slug: string; scrollIntoView?: boolean }) {
  const state = useApi(() => api.academy.lesson(slug))
  const article = useRef<HTMLElement>(null)
  const loaded = state.status === 'success'

  useEffect(() => {
    if (loaded && scrollIntoView) article.current?.scrollIntoView?.({ behavior: 'smooth', block: 'start' })
  }, [loaded, scrollIntoView])

  if (state.status === 'loading') {
    return (
      <article className="panel">
        <p className="text-muted">Cargando lección…</p>
      </article>
    )
  }

  if (state.status === 'error') {
    return (
      <article className="panel grid justify-items-start gap-4">
        {state.httpStatus === 404 ? (
          <p>No encontramos esta lección.</p>
        ) : (
          <p role="alert" className="text-bad">{state.error}</p>
        )}
        <Link to="/aprender" className="btn-ghost">Volver a la academia</Link>
      </article>
    )
  }

  const lesson = state.data
  return (
    <article ref={article} className="panel grid scroll-mt-20 gap-[18px]">
      <div className="flex flex-wrap items-center justify-between gap-2.5">
        <p className="eyebrow">
          Nivel {lesson.level.number} · {lesson.level.title}
        </p>
        <span className="rounded-full bg-surface-2 px-2.5 py-[3px] text-[0.75rem] font-semibold text-muted">
          {lesson.reading_minutes} min de lectura
        </span>
      </div>

      <h2 className="text-[1.6rem] font-extrabold tracking-[-0.02em]">{lesson.title}</h2>

      <div className="grid max-w-[66ch] gap-3">
        {lesson.body.map((block, i) =>
          typeof block === 'string' ? (
            <p key={i}>{block}</p>
          ) : (
            <ul key={i} className="grid list-disc gap-1.5 pl-5 marker:text-felt">
              {block.items.map((item, j) => (
                <li key={j}>{item}</li>
              ))}
            </ul>
          ),
        )}
      </div>

      <Illustration name={lesson.illustration} />

      {lesson.quiz && <LessonQuiz quiz={lesson.quiz} />}

      <nav
        aria-label="Navegación entre lecciones"
        className="flex flex-wrap items-center justify-between gap-3 border-t border-line pt-4"
      >
        {lesson.previous ? (
          <Link to={`/aprender/${lesson.previous.slug}`} className="btn-ghost">
            ← {lesson.previous.title}
          </Link>
        ) : (
          <span />
        )}
        {lesson.next && (
          <Link to={`/aprender/${lesson.next.slug}`} className="btn-primary">
            {lesson.next.title} →
          </Link>
        )}
      </nav>
    </article>
  )
}
