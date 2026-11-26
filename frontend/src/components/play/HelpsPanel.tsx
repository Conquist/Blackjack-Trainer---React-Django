const HELPS = ['Corregir con estrategia básica', 'Mostrar conteo Hi-Lo', 'Mostrar ventaja de la casa']

/** Ayudas de la maqueta. Llegan con el motor de estrategia y el conteo (fase 5). */
export function HelpsPanel() {
  return (
    <section aria-labelledby="helps-title" className="panel">
      <div className="flex items-center justify-between gap-2">
        <h3 id="helps-title" className="text-lg font-bold">
          Ayudas
        </h3>
        <span className="rounded-full bg-surface-2 px-2.5 py-0.5 text-[0.75rem] text-muted">Próximamente</span>
      </div>
      <div className="mt-3 grid gap-3">
        {HELPS.map((label) => (
          <label key={label} className="flex items-center justify-between gap-3 text-muted">
            {label}
            <input type="checkbox" className="size-4" disabled />
          </label>
        ))}
      </div>
    </section>
  )
}
