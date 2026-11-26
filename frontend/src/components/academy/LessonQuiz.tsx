import { useState } from 'react'
import type { LessonQuiz as Quiz } from '../../api/types'
import { signed } from './format'

/** Test opcional de una lección. Se corrige aquí mismo y no se guarda: es para repasar. */
export function LessonQuiz({ quiz }: { quiz: Quiz }) {
  const [chosen, setChosen] = useState<number | null>(null)
  const correct = chosen === quiz.answer

  return (
    <section className="grid gap-2.5">
      <h3 className="text-lg font-bold">Pruébalo (opcional)</h3>
      <p>
        Salen <b>{quiz.cards.join(', ')}</b>. {quiz.question}
      </p>
      <div role="group" aria-label="Respuestas" className="flex flex-wrap gap-2">
        {quiz.options.map((option) => {
          const selected = chosen === option
          const tone = !selected ? '' : correct ? 'border-good text-good' : 'border-bad text-bad'
          return (
            <button
              key={option}
              type="button"
              aria-pressed={selected}
              onClick={() => setChosen(option)}
              className={`btn-ghost min-w-14 border border-transparent font-mono ${tone}`}
            >
              {signed(option)}
            </button>
          )
        })}
      </div>
      <p role="status" className="text-muted">
        {chosen === null ? '' : correct ? quiz.explanation_ok : quiz.explanation_ko}
      </p>
    </section>
  )
}
