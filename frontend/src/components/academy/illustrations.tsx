import type { ReactNode } from 'react'
import { Card, CardBack, type Suit } from '../Card'
import { hiloValue, signed } from './format'

/*
 * Ilustraciones de las lecciones. El backend guarda una clave (Lesson.illustration) y aquí se
 * traduce a un componente. Las claves deben coincidir con apps/academy/content.py.
 */

/** Cartas escritas como "10♠" o "K♥". */
const cards = (...codes: string[]) => codes.map((code) => ({ rank: code.slice(0, -1), suit: code.slice(-1) as Suit }))

function Hand({ codes, size }: { codes: string[]; size?: 'mini' | 'normal' }) {
  return (
    <div className={`flex flex-wrap ${size === 'mini' ? 'gap-1' : 'gap-2'}`}>
      {cards(...codes).map((c, i) => (
        <Card key={i} {...c} size={size} />
      ))}
    </div>
  )
}

function Fig({ children, caption }: { children: ReactNode; caption?: ReactNode }) {
  return (
    <figure className="m-0 grid justify-items-center gap-2 text-center">
      {children}
      {caption && <figcaption className="max-w-[24ch] text-[0.82rem] opacity-85">{caption}</figcaption>}
    </figure>
  )
}

const Big = ({ children, tone }: { children: ReactNode; tone?: 'ok' }) => (
  <div className={`font-mono text-[2rem] font-bold ${tone === 'ok' ? 'text-good' : ''}`}>{children}</div>
)
const Ok = ({ children }: { children: ReactNode }) => <b className="text-good">{children}</b>
const Ko = ({ children }: { children: ReactNode }) => <b className="text-bad">{children}</b>

function Bars({ rows }: { rows: [label: string, width: number, value: string][] }) {
  return (
    <div className="grid w-[min(100%,440px)] gap-2.5">
      {rows.map(([label, width, value]) => (
        <div key={label} className="grid grid-cols-[minmax(0,150px)_1fr_64px] items-center gap-2.5 text-[0.85rem]">
          <span>{label}</span>
          <span className="h-3.5 overflow-hidden rounded-full bg-black/30">
            <i className="block h-full rounded-full bg-felt" style={{ width: `${width}%` }} />
          </span>
          <span className="num text-right">{value}</span>
        </div>
      ))}
    </div>
  )
}

function Flow({ steps }: { steps: string[] }) {
  return (
    <div className="flex flex-wrap items-center justify-center gap-2.5">
      {steps.map((step, i) => (
        <span key={step} className="contents">
          {i > 0 && <b className="text-felt">→</b>}
          <span className="rounded-lg bg-black/30 px-3.5 py-2.5 text-[0.9rem] font-semibold">{step}</span>
        </span>
      ))}
    </div>
  )
}

const MOVES = {
  P: { short: 'P', label: 'Pedir', cls: 'bg-[#c9405a] text-white' },
  S: { short: 'Pl', label: 'Plantarse', cls: 'bg-[#2c8f5a] text-white' },
  D: { short: 'D', label: 'Doblar', cls: 'bg-[#d9a227] text-[#1b1b1b]' },
  R: { short: 'R', label: 'Rendirse', cls: 'bg-[#5a6f80] text-white' },
} as const
const UPCARDS = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'A']
const HARD_ROWS: [string, string][] = [
  ['11', 'DDDDDDDDDD'],
  ['12', 'PPSSSPPPPP'],
  ['13', 'SSSSSPPPPP'],
  ['14', 'SSSSSPPPPP'],
  ['15', 'SSSSSPPPRP'],
  ['16', 'SSSSSPPRRR'],
]

function StrategyGrid() {
  return (
    <div className="grid justify-items-center gap-3">
      <div className="grid grid-cols-[40px_repeat(10,28px)] gap-[3px] font-mono text-[0.72rem] font-bold">
        <div />
        {UPCARDS.map((u) => (
          <div key={u} className="grid h-[26px] place-items-center opacity-70">{u}</div>
        ))}
        {HARD_ROWS.map(([total, row]) => (
          <div key={total} className="contents">
            <div className="grid h-[26px] place-items-center opacity-70">{total}</div>
            {[...row].map((m, i) => {
              const move = MOVES[m as keyof typeof MOVES]
              return (
                <div key={i} className={`grid h-[26px] place-items-center rounded ${move.cls}`}>{move.short}</div>
              )
            })}
          </div>
        ))}
      </div>
      <div className="flex flex-wrap justify-center gap-3 text-[0.78rem]">
        {Object.values(MOVES).map((m) => (
          <span key={m.label}>
            <i className={`mr-1.5 inline-block size-2.5 rounded-[2px] align-[-1px] ${m.cls}`} />
            {m.short} {m.label}
          </span>
        ))}
      </div>
    </div>
  )
}

const HILO_GROUPS = [
  { value: 1, codes: ['2♠', '3♥', '4♣', '5♦', '6♠'], tone: 'text-good', caption: 'Cartas bajas: favorecen a la banca.' },
  { value: 0, codes: ['7♥', '8♣', '9♦'], tone: 'text-muted', caption: 'Neutras: no cambian el conteo.' },
  { value: -1, codes: ['10♠', 'J♥', 'Q♣', 'K♦', 'A♠'], tone: 'text-bad', caption: 'Altas: favorecen al jugador.' },
]

function HiloValues() {
  return (
    <div className="grid w-full grid-cols-1 gap-3 min-[560px]:grid-cols-3">
      {HILO_GROUPS.map((g) => (
        <div
          key={g.value}
          role="group"
          aria-label={signed(g.value)}
          className="grid justify-items-start gap-2.5 rounded-card bg-bg p-3.5"
        >
          <span className={`font-mono text-[1.6rem] font-bold ${g.tone}`}>{signed(g.value)}</span>
          <Hand codes={g.codes} size="mini" />
          <span className="text-[0.86rem] text-muted">{g.caption}</span>
        </div>
      ))}
    </div>
  )
}

// K, 4, 7, 2, A, 5, 6: valor Hi-Lo de cada carta y Running Count acumulado tras ella.
const TALLY = cards('K♠', '4♥', '7♣', '2♦', 'A♠', '5♥', '6♣').reduce<
  { card: ReturnType<typeof cards>[number]; value: number; rc: number }[]
>((steps, card) => {
  const value = hiloValue(card.rank)
  return [...steps, { card, value, rc: (steps.at(-1)?.rc ?? 0) + value }]
}, [])

function RunningTally() {
  return (
    <div className="flex flex-wrap justify-center gap-2.5">
      {TALLY.map(({ card, value, rc }, i) => (
        <figure key={i} className="m-0 grid justify-items-center gap-1.5">
          <Card {...card} />
          <span className="font-mono text-[0.8rem] font-bold opacity-80">{signed(value)}</span>
          <span data-testid="tally-rc" className="rounded-md bg-black/35 px-2 py-0.5 font-mono text-[0.95rem] font-bold">
            {signed(rc)}
          </span>
        </figure>
      ))}
    </div>
  )
}

const ILLUSTRATIONS: Record<string, { label: string; render: () => ReactNode; wide?: boolean }> = {
  'objective-hands': {
    label: 'Ejemplos de manos: un blackjack, un 18 y una mano que se pasa de 21',
    render: () => (
      <>
        <Fig caption={<><Ok>Blackjack</Ok> · paga 3:2</>}><Hand codes={['A♠', 'K♥']} /></Fig>
        <Fig caption="18 · buena mano"><Hand codes={['10♣', '8♦']} /></Fig>
        <Fig caption={<Ko>25 · te pasas</Ko>}><Hand codes={['K♠', '7♥', '8♣']} /></Fig>
      </>
    ),
  },
  'card-values': {
    label: 'Valor de las cartas: los números, las figuras y el As',
    render: () => (
      <>
        <Fig caption="2 a 9: su número"><Hand codes={['2♠', '9♥']} /></Fig>
        <Fig caption="Figuras: 10"><Hand codes={['J♣', 'Q♦', 'K♠']} /></Fig>
        <Fig caption="A + 6 = soft 17 (o 7)"><Hand codes={['A♥', '6♣']} /></Fig>
      </>
    ),
  },
  'dealer-flow': {
    label: 'La banca pide carta con 16 o menos y se planta con 17 o más',
    render: () => <Flow steps={['Banca con 16 o menos', 'Pide carta', '17 o más', 'Se planta']} />,
  },
  'strategy-grid': {
    label: 'Tabla de estrategia básica para manos duras de 11 a 16 según la carta de la banca',
    render: () => <StrategyGrid />,
  },
  'double-split': {
    label: 'Ejemplos de doblar y dividir: 11 contra 6, pareja de ases y pareja de dieces',
    render: () => (
      <>
        <Fig caption={<>11 vs 6 · <Ok>Doblar</Ok></>}><Hand codes={['6♣', '5♥']} /></Fig>
        <Fig caption={<>Ases · <Ok>Dividir siempre</Ok></>}><Hand codes={['A♠', 'A♦']} /></Fig>
        <Fig caption={<>20 · <Ko>Nunca dividir</Ko></>}><Hand codes={['10♠', '10♥']} /></Fig>
      </>
    ),
  },
  surrender: {
    label: '16 contra un 10 de la banca: rendirse',
    render: () => (
      <>
        <Fig caption="Tu mano: 16"><Hand codes={['10♣', '6♠']} /></Fig>
        <Fig><Big>vs</Big></Fig>
        <Fig caption={<>Banca: 10 · <b>Rendirse</b></>}>
          <div className="flex gap-2"><Card rank="K" suit="♥" /><CardBack /></div>
        </Fig>
      </>
    ),
  },
  'bet-unit': {
    label: '1.000 fichas entre 100 unidades: 10 fichas por unidad',
    render: () => (
      <>
        <Fig caption="Saldo"><Big>1.000</Big></Fig>
        <Fig caption="unidades"><Big>÷ 100</Big></Fig>
        <Fig caption="fichas por unidad"><Big tone="ok">10</Big></Fig>
      </>
    ),
  },
  'house-edge': {
    label: 'Ventaja de la casa sin estrategia, con estrategia básica y con conteo Hi-Lo',
    render: () => (
      <Bars rows={[['Sin estrategia', 100, '−2,0 %'], ['Estrategia básica', 22, '−0,4 %'], ['Con conteo Hi-Lo', 50, '+1,0 %']]} />
    ),
  },
  'rich-shoe': {
    label: 'Sabot rico en cartas altas frente a sabot rico en cartas bajas',
    render: () => (
      <>
        <Fig caption={<>Sabot rico en cartas altas<br /><Ok>bueno para ti</Ok></>}>
          <Hand codes={['K♠', 'A♥', '10♦', 'Q♣']} />
        </Fig>
        <Fig caption={<>Rico en cartas bajas<br /><Ko>bueno para la banca</Ko></>}>
          <Hand codes={['3♠', '5♥', '4♦', '6♣']} />
        </Fig>
      </>
    ),
  },
  'hilo-values': {
    label: 'Valores Hi-Lo: +1 del 2 al 6, 0 del 7 al 9 y −1 del 10 al As',
    render: () => <HiloValues />,
    wide: true,
  },
  'running-tally': {
    label: 'Running Count carta a carta: K, 4, 7, 2, A, 5 y 6 terminan en +2',
    render: () => <RunningTally />,
  },
  'true-count': {
    label: 'Running Count +6 entre 3 barajas restantes: True Count +2',
    render: () => (
      <>
        <Fig caption="Running Count"><Big>+6</Big></Fig>
        <Fig caption="barajas restantes"><Big>÷ 3</Big></Fig>
        <Fig caption="True Count"><Big tone="ok">+2</Big></Fig>
      </>
    ),
  },
  'bet-ramp': {
    label: 'Rampa de apuestas: de 1 a 8 unidades según el True Count',
    render: () => (
      <Bars rows={[['TC +1 o menos', 12, '1 u.'], ['TC +2', 25, '2 u.'], ['TC +3', 50, '4 u.'], ['TC +4 o más', 100, '8 u.']]} />
    ),
  },
  'insurance-tc3': {
    label: 'Con la banca mostrando un As y True Count +3 o más, toma el seguro',
    render: () => (
      <>
        <Fig caption="Banca muestra As">
          <div className="flex gap-2"><Card rank="A" suit="♥" /><CardBack /></div>
        </Fig>
        <Fig caption="→ Toma el seguro"><Big tone="ok">TC ≥ +3</Big></Fig>
      </>
    ),
  },
  'sixteen-vs-ten': {
    label: '16 contra 10 con True Count 0 o más: plantarse',
    render: () => (
      <>
        <Fig caption="16"><Hand codes={['9♣', '7♦']} /></Fig>
        <Fig><Big>vs</Big></Fig>
        <Fig caption="Banca: 10">
          <div className="flex gap-2"><Card rank="10" suit="♠" /><CardBack /></div>
        </Fig>
        <Fig caption="→ Plantarse"><Big tone="ok">TC ≥ 0</Big></Fig>
      </>
    ),
  },
}

/** Ilustración de una lección sobre el tapete. Si la clave no existe no pinta nada. */
export function Illustration({ name }: { name: string }) {
  const illustration = ILLUSTRATIONS[name]
  if (!illustration) return null
  return (
    <div
      role="img"
      aria-label={illustration.label}
      className={`flex flex-wrap items-end justify-center gap-[22px] overflow-x-auto rounded-xl bg-[radial-gradient(130%_100%_at_50%_0%,var(--color-table),var(--color-table-deep))] px-[18px] py-6 text-felt-ink ${illustration.wide ? '[&>*]:w-full' : ''}`}
    >
      {illustration.render()}
    </div>
  )
}
