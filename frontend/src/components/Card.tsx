export type Suit = '♠' | '♥' | '♦' | '♣'

const SIZES = {
  mini: { box: 'w-[34px] rounded-[5px]', rank: 'top-[3px] left-1 text-[0.75rem]', suit: 'text-base' },
  normal: { box: 'w-16 rounded-[7px]', rank: 'top-[5px] left-[7px] text-[1.05rem]', suit: 'text-[1.7rem]' },
  big: { box: 'w-24 rounded-[7px]', rank: 'top-[7px] left-[9px] text-[1.4rem]', suit: 'text-[2.6rem]' },
}

/** Carta de la baraja con el estilo de la maqueta (blanca, palo centrado, rojas para ♥ y ♦). */
export function Card({ rank, suit, size = 'normal' }: { rank: string; suit: Suit; size?: keyof typeof SIZES }) {
  const s = SIZES[size]
  const red = suit === '♥' || suit === '♦'
  return (
    <div
      className={`relative aspect-[5/7] flex-none border border-[#cfd4cf] bg-[#fdfdfb] font-display font-bold shadow-[0_2px_6px_rgba(0,0,0,.25)] ${s.box} ${red ? 'text-[#c0392b]' : 'text-[#1b1b1b]'}`}
    >
      <span data-testid="card-rank" className={`absolute leading-none ${s.rank}`}>
        {rank}
      </span>
      <span className={`absolute inset-0 grid place-items-center ${s.suit}`}>{suit}</span>
    </div>
  )
}

/** Carta boca abajo (la carta oculta de la banca). Con `label` se anuncia como imagen. */
export function CardBack({ label, size = 'normal' }: { label?: string; size?: 'normal' | 'big' }) {
  return (
    <div
      role={label ? 'img' : undefined}
      aria-label={label}
      className={`aspect-[5/7] flex-none rounded-[7px] border-[3px] border-[#fdfdfb] bg-[repeating-linear-gradient(45deg,#7b1e17_0_6px,#962a21_6px_12px)] shadow-[0_2px_6px_rgba(0,0,0,.25)] ${size === 'big' ? 'w-24' : 'w-16'}`}
    />
  )
}
