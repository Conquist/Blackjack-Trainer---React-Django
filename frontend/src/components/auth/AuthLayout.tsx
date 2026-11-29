import type { ReactNode } from 'react'
import { Link, NavLink } from 'react-router-dom'

const features = [
  'Mesa contra la banca con reglas configurables.',
  'Academia abierta: de las reglas al True Count.',
  'Ejercicios de Hi-Lo y estadísticas de tus errores.',
]

const card =
  'relative aspect-[5/7] w-12 flex-none rounded-[7px] border border-[#cfd4cf] bg-[#fdfdfb] font-display font-bold text-[#1b1b1b] shadow-[0_8px_20px_rgba(0,0,0,.45)] min-[821px]:w-24'

function CardFan() {
  return (
    <div className="flex pt-5 pl-5" aria-hidden="true">
      <div className={`${card} translate-y-2.5 -rotate-12`}>
        <span className="absolute top-1.5 left-2 text-base leading-none min-[821px]:text-[1.4rem]">A</span>
        <span className="absolute inset-0 grid place-items-center text-2xl min-[821px]:text-[2.6rem]">♠</span>
      </div>
      <div className={`${card} -ml-[26px] -rotate-3 text-[#c0392b]`}>
        <span className="absolute top-1.5 left-2 text-base leading-none min-[821px]:text-[1.4rem]">K</span>
        <span className="absolute inset-0 grid place-items-center text-2xl min-[821px]:text-[2.6rem]">♥</span>
      </div>
      <div
        className={`${card} -ml-[26px] translate-y-2 rotate-[7deg] border-[3px] border-[#fdfdfb] bg-[repeating-linear-gradient(45deg,#7b1e17_0_6px,#962a21_6px_12px)]`}
      />
    </div>
  )
}

const tab = ({ isActive }: { isActive: boolean }) =>
  `rounded-[6px] p-[9px] text-center font-semibold ${isActive ? 'bg-surface-2 text-ink' : 'text-muted hover:text-ink'}`

/**
 * Pantallas de acceso (maqueta: #login y #registro): arte a la izquierda y formulario a la derecha.
 * Las de los enlaces del correo (activar, recuperar contraseña) van sin las pestañas (`tabs={false}`).
 */
export function AuthLayout({ title, tabs = true, children }: { title: string; tabs?: boolean; children: ReactNode }) {
  return (
    <main className="p-3 min-[821px]:p-6">
      <div className="grid overflow-hidden rounded-2xl bg-surface min-[821px]:min-h-[calc(100dvh-48px)] min-[821px]:grid-cols-[minmax(0,1.05fr)_minmax(0,1fr)]">
        <section className="flex flex-col gap-4 bg-[radial-gradient(120%_90%_at_30%_0%,var(--color-table),var(--color-table-deep))] p-6 text-felt-ink min-[821px]:gap-7 min-[821px]:p-10">
          <Link to="/" className="flex items-center gap-2.5 text-[1.05rem] font-extrabold tracking-tight">
            <span className="grid size-8 place-items-center rounded-card bg-felt font-mono text-[0.82rem] font-bold text-on-accent">
              21
            </span>
            Blackjack Trainer
          </Link>
          <CardFan />
          <h2 className="max-w-[16ch] text-[clamp(1.6rem,3vw,2.2rem)] font-extrabold tracking-[-0.02em]">
            Juega, aprende y cuenta cartas.
          </h2>
          <ul className="hidden max-w-[40ch] gap-3 min-[821px]:grid">
            {features.map((f, i) => (
              <li key={f} className="grid grid-cols-[22px_1fr] gap-2.5 opacity-90">
                <b className="font-mono text-felt">{String(i + 1).padStart(2, '0')}</b>
                <span>{f}</span>
              </li>
            ))}
          </ul>
          <p className="mt-auto hidden text-[0.8rem] opacity-65 min-[821px]:block">
            Solo fichas virtuales. Aquí no se apuesta dinero real.
          </p>
        </section>

        <section className="grid content-center justify-items-center px-5 py-7 min-[821px]:p-10">
          <div className="grid w-full max-w-[400px] gap-4">
            {tabs && (
              <nav className="grid grid-cols-2 gap-1 rounded-card bg-bg p-1" aria-label="Acceso">
                <NavLink to="/login" className={tab}>
                  Iniciar sesión
                </NavLink>
                <NavLink to="/registro" className={tab}>
                  Crear cuenta
                </NavLink>
              </nav>
            )}
            <h1 className="text-[1.8rem] font-extrabold">{title}</h1>
            {children}
          </div>
        </section>
      </div>
    </main>
  )
}
