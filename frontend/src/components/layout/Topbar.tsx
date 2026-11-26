import { useAuth } from '../../auth/useAuth'
import { useLogout } from '../../auth/useLogout'
import { Brand } from './Brand'

const formatChips = (n: number) =>
  n.toLocaleString('es-ES', { minimumFractionDigits: 2, maximumFractionDigits: 2, useGrouping: 'always' })

/** Cabecera con la cartera de saldo virtual del usuario y el avatar para cerrar sesión. */
export function Topbar() {
  const { user, reload } = useAuth()
  const logout = useLogout()
  if (!user) return null
  const canReload = Number(user.virtual_balance) < 1000

  return (
    <header className="sticky top-0 z-5 bg-surface shadow-[0_2px_12px_rgba(0,0,0,.25)]">
      <div className="relative mx-auto flex min-h-15 max-w-[1120px] items-center justify-end gap-3 px-4 min-[900px]:justify-center">
        <div className="mr-auto min-[900px]:hidden">
          <Brand showName={false} />
        </div>

        <div className="flex items-stretch overflow-hidden rounded-card bg-bg">
          <div className="flex items-center gap-2 px-3.5 py-2 font-bold whitespace-nowrap">
            <span className="size-3.5 rounded-full bg-chip shadow-[inset_0_0_0_3px_var(--color-bg),inset_0_0_0_4px_var(--color-chip)]" />
            <span className="num">{formatChips(Number(user.virtual_balance))}</span>
            <span className="text-muted max-[480px]:hidden">fichas</span>
          </div>
          <button
            type="button"
            onClick={() => reload().catch(() => undefined)}
            disabled={!canReload}
            title={canReload ? 'Recargar el saldo hasta 1.000 fichas' : 'Ya tienes 1.000 fichas o más'}
            className="btn-primary rounded-none disabled:opacity-60"
          >
            Recargar
          </button>
        </div>

        <button
          type="button"
          onClick={logout}
          title="Cerrar sesión"
          aria-label={`Cerrar sesión de ${user.username}`}
          className="grid size-9 flex-none place-items-center rounded-full bg-surface-2 text-[0.85rem] font-bold hover:bg-line min-[900px]:absolute min-[900px]:right-4"
        >
          {user.username.charAt(0).toUpperCase()}
        </button>
      </div>
    </header>
  )
}
