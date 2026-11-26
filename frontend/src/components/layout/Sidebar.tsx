import { NavLink } from 'react-router-dom'
import { useLogout } from '../../auth/useLogout'
import { Brand } from './Brand'
import { navItems } from './navItems'

/** Barra lateral fija en escritorio; barra de pestañas inferior en móvil (< 900px). */
export function Sidebar() {
  const logout = useLogout()
  return (
    <aside
      className="fixed inset-x-0 bottom-0 z-10 flex bg-surface px-2 pt-1.5 pb-[calc(6px+env(safe-area-inset-bottom))] shadow-[0_-2px_16px_rgba(0,0,0,.3)]
        min-[900px]:inset-y-0 min-[900px]:right-auto min-[900px]:w-side min-[900px]:flex-col min-[900px]:gap-5 min-[900px]:px-3 min-[900px]:py-4 min-[900px]:shadow-[2px_0_16px_rgba(0,0,0,.25)]"
    >
      <div className="hidden min-[900px]:block">
        <Brand />
      </div>

      <nav className="grid w-full auto-cols-fr grid-flow-col gap-0.5 min-[900px]:grid-flow-row">
        <span className="hidden px-3 pt-3.5 pb-1.5 text-[0.68rem] font-bold tracking-widest text-muted uppercase min-[900px]:block">
          Menú
        </span>
        {navItems.map(({ to, label, Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              `group flex flex-col items-center gap-1 rounded-card px-1 py-2 text-[0.68rem] font-semibold whitespace-nowrap transition-colors
               min-[900px]:flex-row min-[900px]:gap-3 min-[900px]:px-3 min-[900px]:py-2.5 min-[900px]:text-[15px]
               ${isActive ? 'bg-surface-2 text-ink [&_svg]:text-felt' : 'text-muted hover:bg-surface-2 hover:text-ink'}`
            }
          >
            <Icon className="size-[18px] flex-none" />
            {label}
          </NavLink>
        ))}
      </nav>

      <p className="mt-auto hidden px-3 text-[0.78rem] text-muted min-[900px]:block">
        Saldo virtual, sin dinero real.
        <br />
        <button type="button" onClick={logout} className="hover:text-ink hover:underline">
          Cerrar sesión
        </button>
      </p>
    </aside>
  )
}
