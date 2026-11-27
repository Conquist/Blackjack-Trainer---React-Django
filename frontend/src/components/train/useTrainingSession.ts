import { useRef, useState } from 'react'
import { api, ApiError } from '../../api/client'
import type { AttemptPayload, TrainingAttempt, TrainingMode, TrainingSettings } from '../../api/types'

/**
 * Sesión de un ejercicio con unos ajustes. Se crea en el primer intento y cada intento la
 * reutiliza; con otros ajustes, el ejercicio se vuelve a montar y empieza otra sesión.
 */
export function useTrainingSession(mode: TrainingMode, settings: TrainingSettings) {
  const sessionId = useRef<number | null>(null)
  const [score, setScore] = useState({ correct: 0, total: 0 })

  const submit = async (attempt: AttemptPayload): Promise<TrainingAttempt> => {
    if (sessionId.current === null) sessionId.current = (await api.training.start(mode, settings)).id
    try {
      const graded = await api.training.answer(sessionId.current, attempt)
      setScore((s) => ({ correct: s.correct + (graded.is_correct ? 1 : 0), total: s.total + 1 }))
      return graded
    } catch (e) {
      // Si la sesión ya se cerró (p. ej. se empezó otra en otra pestaña), el siguiente intento abre otra.
      if (e instanceof ApiError && e.status === 409) sessionId.current = null
      throw e
    }
  }

  return { submit, score }
}
