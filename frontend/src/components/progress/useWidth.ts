import { useEffect, useRef, useState } from 'react'

/** Ancho si aún no se ha medido (y en los tests, sin ResizeObserver). */
const DEFAULT_WIDTH = 520
const MIN_WIDTH = 260

/** Ancho real del <svg>: así los textos miden siempre 11 px, también en el móvil. */
export function useWidth() {
  const ref = useRef<SVGSVGElement>(null)
  const [width, setWidth] = useState(DEFAULT_WIDTH)
  useEffect(() => {
    const el = ref.current
    if (!el || typeof ResizeObserver === 'undefined') return
    const observer = new ResizeObserver(([entry]) => setWidth(Math.max(MIN_WIDTH, Math.round(entry.contentRect.width))))
    observer.observe(el)
    return () => observer.disconnect()
  }, [])
  return [ref, width] as const
}
