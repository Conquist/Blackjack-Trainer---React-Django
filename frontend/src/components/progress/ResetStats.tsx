import { useId, useState } from 'react'
import { api, ApiError } from '../../api/client'

/**
 * «Borrar mis estadísticas»: pide confirmación y borra las tandas de Entrenar y el historial de la
 * mesa. El saldo y las reglas de la mesa no se tocan.
 */
export function ResetStats({ onDone }: { onDone: () => void }) {
  const [open, setOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const titleId = useId()
  const textId = useId()

  const close = () => {
    setOpen(false)
    setError(null)
  }

  const confirm = async () => {
    setBusy(true)
    setError(null)
    try {
      await api.progress.reset()
      close()
      onDone()
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'No se han podido borrar tus estadísticas.')
    } finally {
      setBusy(false)
    }
  }

  if (!open) {
    return (
      <div className="mb-5 flex justify-end">
        <button type="button" className="btn-ghost" onClick={() => setOpen(true)}>
          Borrar mis estadísticas
        </button>
      </div>
    )
  }
  return (
    <div role="alertdialog" aria-labelledby={titleId} aria-describedby={textId} className="panel mb-5 grid gap-3 border-bad/60">
      <h2 id={titleId} className="text-[1.1rem] font-bold">
        ¿Borrar todas tus estadísticas?
      </h2>
      <p id={textId} className="text-[0.9rem] text-muted">
        Se borran tus tandas de Entrenar y tu historial de la mesa (manos, jugadas y movimientos de saldo), y no se
        pueden recuperar. Tu saldo y las reglas de la mesa se quedan como están.
      </p>
      {error && (
        <p role="alert" className="text-bad">
          {error}
        </p>
      )}
      <div className="flex flex-wrap gap-2">
        <button type="button" className="btn-danger" disabled={busy} onClick={confirm}>
          Sí, borrar todo
        </button>
        <button type="button" className="btn-ghost" disabled={busy} onClick={close}>
          Cancelar
        </button>
      </div>
    </div>
  )
}
