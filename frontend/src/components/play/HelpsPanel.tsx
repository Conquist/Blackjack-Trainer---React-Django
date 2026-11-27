export interface Helps {
  correction: boolean
  count: boolean
}

const HELPS: [keyof Helps, string][] = [
  ['correction', 'Corregir con estrategia básica'],
  ['count', 'Mostrar conteo Hi-Lo'],
]

/** Ayudas de la mesa (según la maqueta). */
export function HelpsPanel({ helps, onChange }: { helps: Helps; onChange: (helps: Helps) => void }) {
  return (
    <section aria-labelledby="helps-title" className="panel">
      <h3 id="helps-title" className="text-lg font-bold">
        Ayudas
      </h3>
      <div className="mt-2 grid">
        {HELPS.map(([key, label]) => (
          <label key={key} className="flex cursor-pointer items-center justify-between gap-2.5 py-1.5 text-[0.9rem]">
            {label}
            <input
              type="checkbox"
              className="size-[18px] accent-felt"
              checked={helps[key]}
              onChange={(e) => onChange({ ...helps, [key]: e.target.checked })}
            />
          </label>
        ))}
      </div>
    </section>
  )
}
