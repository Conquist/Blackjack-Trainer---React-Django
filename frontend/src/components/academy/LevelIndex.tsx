import { Link } from 'react-router-dom'
import type { LevelIndex as Level } from '../../api/types'

/** Índice de la academia: niveles numerados con sus lecciones. Todas abiertas. */
export function LevelIndex({ levels, currentSlug }: { levels: Level[]; currentSlug: string | undefined }) {
  return (
    <nav
      aria-label="Índice de la academia"
      className="panel grid gap-3.5 p-3.5 min-[900px]:sticky min-[900px]:top-[76px] min-[900px]:max-h-[calc(100vh-96px)] min-[900px]:overflow-auto"
    >
      {levels.map((level) => (
        <div key={level.slug} className="grid gap-0.5">
          <h3 className="mb-1 flex items-center gap-2.5 text-[0.9rem] font-bold">
            <span className="grid size-6 place-items-center rounded-md bg-surface-2 font-mono text-[0.75rem] text-felt">
              {level.number}
            </span>
            {level.title}
          </h3>
          {level.lessons.map((lesson) => {
            const current = lesson.slug === currentSlug
            return (
              <Link
                key={lesson.slug}
                to={`/aprender/${lesson.slug}`}
                aria-current={current ? 'page' : undefined}
                className={`rounded-md py-[7px] pr-2.5 pl-[34px] text-[0.88rem] transition-colors ${
                  current
                    ? 'bg-surface-2 text-ink shadow-[inset_3px_0_0_var(--color-felt)]'
                    : 'text-muted hover:bg-surface-2 hover:text-ink'
                }`}
              >
                {lesson.title}
              </Link>
            )
          })}
        </div>
      ))}
    </nav>
  )
}
