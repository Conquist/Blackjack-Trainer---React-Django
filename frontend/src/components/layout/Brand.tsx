import { Link } from 'react-router-dom'

export function Brand({ showName = true }: { showName?: boolean }) {
  return (
    <Link to="/" className="flex items-center gap-2.5 px-2 py-1 font-extrabold tracking-tight whitespace-nowrap">
      <span className="grid size-8 place-items-center rounded-card bg-felt font-mono text-[0.82rem] font-bold text-on-accent">
        21
      </span>
      {showName && <span className="text-[1.05rem]">Blackjack Trainer</span>}
    </Link>
  )
}
