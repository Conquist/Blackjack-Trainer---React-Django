import { useEffect, useState } from 'react'
import { ApiError } from '../api/client'

type State<T> =
  | { status: 'loading'; data: null; error: null }
  | { status: 'success'; data: T; error: null }
  /** `httpStatus` es el código de la respuesta si el error vino de la API (p. ej. 404). */
  | { status: 'error'; data: null; error: string; httpStatus: number | null }

/** Llama a una función de la API al montar el componente y expone su estado. */
export function useApi<T>(fetcher: () => Promise<T>): State<T> {
  const [state, setState] = useState<State<T>>({ status: 'loading', data: null, error: null })

  useEffect(() => {
    let active = true
    fetcher()
      .then((data) => active && setState({ status: 'success', data, error: null }))
      .catch(
        (e: unknown) =>
          active &&
          setState({
            status: 'error',
            data: null,
            error: e instanceof Error ? e.message : String(e),
            httpStatus: e instanceof ApiError ? e.status : null,
          }),
      )
    return () => {
      active = false
    }
  }, [])

  return state
}
