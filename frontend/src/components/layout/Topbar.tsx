import { useState } from 'react'
import { Brand } from './Brand'

const INITIAL_BALANCE = 1000
const formatChips = (n: number) =>
  n.toLocaleString('es-ES', { minimumFractionDigits: 2, maximumFractionDigits: 2, useGrouping: 'always' })

/** Cabecera con la cartera de saldo virtual. El saldo vendrá del usuario cuando haya autenticación. */
export function Topbar() {
  const [balance, setBalance] = useState(INITIAL_BALANCE)

  return (
    <header className="sticky top-0 z-5 bg-surface shadow-[0_2px_12px_rgba(0,0,0,.25)]">
      <div className="relative mx-auto flex min-h-15 max-w-[1120px] items-center justify-center gap-3 px-4">
        <div className="mr-auto min-[900px]:hidden">
          <Brand showName={false} />
        </div>

        <div className="flex items-stretch overflow-hidden rounded-card bg-bg">
          <div className="flex items-center gap-2 px-3.5 py-2 font-bold whitespace-nowrap">
            <span className="size-3.5 rounded-full bg-chip shadow-[inset_0_0_0_3px_var(--color-bg),inset_0_0_0_4px_var(--color-chip)]" />
            <span className="num">{formatChips(balance)}</span>
            <span className="text-muted max-[480px]:hidden">fichas</span>
          </div>
          <button className="btn-primary rounded-none" onClick={() => setBalance(INITIAL_BALANCE)}>
            Recargar
          </button>
        </div>

        <div className="absolute right-4 hidden size-9 place-items-center rounded-full bg-surface-2 text-[0.85rem] font-bold min-[900px]:grid">
          SA
        </div>
      </div>
    </header>
  )
}
