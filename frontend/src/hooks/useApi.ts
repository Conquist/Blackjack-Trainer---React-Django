import { useEffect, useState } from 'react'

type State<T> =
  | { status: 'loading'; data: null; error: null }
  | { status: 'success'; data: T; error: null }
  | { status: 'error'; data: null; error: string }

/** Llama a una función de la API al montar el componente y expone su estado. */
export function useApi<T>(fetcher: () => Promise<T>): State<T> {
  const [state, setState] = useState<State<T>>({ status: 'loading', data: null, error: null })

  useEffect(() => {
    let active = true
    fetcher()
      .then((data) => active && setState({ status: 'success', data, error: null }))
      .catch((e: unknown) =>
        active && setState({ status: 'error', data: null, error: e instanceof Error ? e.message : String(e) }),
      )
    return () => {
      active = false
    }
  }, [])

  return state
}
