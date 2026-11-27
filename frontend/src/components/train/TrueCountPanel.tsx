const EXAMPLE: [string, string][] = [
  ['+6', 'Running Count'],
  ['3', 'Barajas restantes'],
  ['+2', 'True Count'],
]

/** Recordatorio de la maqueta: del Running Count al True Count. */
export function TrueCountPanel() {
  return (
    <section aria-labelledby="rc-to-tc-title" className="panel">
      <h3 id="rc-to-tc-title" className="text-lg font-bold">
        Del RC al True Count
      </h3>
      <div className="mt-2.5 grid grid-cols-3 gap-2.5 text-center">
        {EXAMPLE.map(([value, label], i) => (
          <div key={label}>
            <b className={`block font-mono text-[1.4rem] font-bold ${i === EXAMPLE.length - 1 ? 'text-felt' : ''}`}>
              {value}
            </b>
            <span className="text-[0.76rem] text-muted">{label}</span>
          </div>
        ))}
      </div>
      <p className="mt-2.5 text-[0.86rem] text-muted">Con TC +2 o más, la ventaja pasa al jugador y se sube la apuesta.</p>
    </section>
  )
}
