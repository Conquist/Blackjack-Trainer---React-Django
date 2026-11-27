import type { ReactNode } from 'react'
import { Card, CardBack, type Suit } from '../Card'
import { hiloValue, signed } from './format'
import { StrategyTable } from './StrategyTable'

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

/** Barras divergentes desde un eje central: lo negativo hacia la izquierda y lo positivo hacia la derecha. */
function DivergingBars({ rows }: { rows: [label: string, value: number, text: string][] }) {
  const max = Math.max(...rows.map(([, v]) => Math.abs(v)))
  const width = (v: number) => `${Math.round((Math.abs(v) / max) * 100)}%`
  return (
    <div className="grid w-[min(100%,520px)] gap-2.5">
      {rows.map(([label, value, text]) => (
        <div
          key={label}
          data-testid="edge-row"
          className="grid grid-cols-[minmax(0,140px)_1fr_1fr_64px] items-center text-[0.85rem]"
        >
          <span data-testid="edge-label" className="pr-2.5">{label}</span>
          <span className="flex h-3.5 justify-end border-r-2 border-felt-ink/60 bg-black/30">
            {value < 0 && <i data-testid="bar-left" className="block h-full rounded-l-full bg-bad" style={{ width: width(value) }} />}
          </span>
          <span className="flex h-3.5 bg-black/30">
            {value > 0 && <i data-testid="bar-right" className="block h-full rounded-r-full bg-good" style={{ width: width(value) }} />}
          </span>
          <span data-testid="edge-value" className={`num text-right ${value < 0 ? 'text-bad' : 'text-good'}`}>{text}</span>
        </div>
      ))}
      <div className="grid grid-cols-[minmax(0,140px)_1fr_1fr_64px] text-[0.72rem] opacity-70">
        <span />
        <span className="pr-2 text-right">← a favor de la casa</span>
        <span className="pl-2">a favor del jugador →</span>
        <span />
      </div>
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

/** Lista de pares regla/valor, para resumir las reglas de una mesa. */
function RuleList({ rows }: { rows: [rule: string, value: string, good?: boolean][] }) {
  return (
    <dl className="grid w-[min(100%,460px)] grid-cols-[1fr_auto] gap-x-4 gap-y-2 text-[0.86rem]">
      {rows.map(([rule, value, good]) => (
        <div key={rule} className="contents">
          <dt className="opacity-85">{rule}</dt>
          <dd className={`m-0 text-right font-semibold ${good === false ? 'text-bad' : good ? 'text-good' : ''}`}>{value}</dd>
        </div>
      ))}
    </dl>
  )
}

// Wizard of Odds: H17, blackjack 3:2, doblar tras separar, sin rendición.
const DECK_ODDS: [decks: string, blackjack: string, edge: string][] = [
  ['1', '4,83 %', '0,01 %'],
  ['2', '4,78 %', '0,34 %'],
  ['4', '4,76 %', '0,50 %'],
  ['6', '4,75 %', '0,55 %'],
  ['8', '4,75 %', '0,58 %'],
]

function DeckOdds() {
  return (
    <div className="grid justify-items-center gap-3">
      <table className="border-separate border-spacing-x-5 border-spacing-y-1.5 text-[0.9rem]">
        <caption className="pb-1 text-[0.8rem] font-semibold">Según el número de barajas</caption>
        <thead>
          <tr className="text-[0.78rem] opacity-75">
            <th scope="col">Barajas</th>
            <th scope="col">Te sale blackjack</th>
            <th scope="col">Ventaja de la casa</th>
          </tr>
        </thead>
        <tbody className="num text-center">
          {DECK_ODDS.map(([decks, bj, edge]) => (
            <tr key={decks}>
              <th scope="row" className="font-bold text-felt">{decks}</th>
              <td>{bj}</td>
              <td>{edge}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="text-center text-[0.76rem] opacity-75">
        Con H17, blackjack 3:2, doblar tras separar y sin rendición (Wizard of Odds). Con S17, la ventaja baja unos 0,2 puntos.
      </p>
    </div>
  )
}

const Back = ({ rank, suit }: { rank: string; suit: '♠' | '♥' | '♦' | '♣' }) => (
  <div className="flex gap-2"><Card rank={rank} suit={suit} /><CardBack /></div>
)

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
  'hit-stand': {
    label: 'Pedir o plantarse: 13 contra un 6 se planta y 13 contra un 10 se pide',
    render: () => (
      <>
        <Fig caption={<>13 vs 6 · <Ok>Plantarse</Ok></>}><Hand codes={['10♣', '3♦']} /></Fig>
        <Fig caption="Banca: 6"><Back rank="6" suit="♥" /></Fig>
        <Fig><Big>·</Big></Fig>
        <Fig caption={<>13 vs 10 · <Ko>Pedir</Ko></>}><Hand codes={['9♠', '4♥']} /></Fig>
        <Fig caption="Banca: 10"><Back rank="10" suit="♣" /></Fig>
      </>
    ),
  },
  'double-down': {
    label: 'Doblar: con 11 contra un 6 se duplica la apuesta y se recibe una sola carta',
    render: () => (
      <>
        <Fig caption="Tu mano: 11"><Hand codes={['6♣', '5♥']} /></Fig>
        <Fig caption="apuesta doble"><Big tone="ok">× 2</Big></Fig>
        <Fig caption="una sola carta más"><Hand codes={['6♣', '5♥', 'K♠']} /></Fig>
      </>
    ),
  },
  'split-pair': {
    label: 'Separar: una pareja de ochos se convierte en dos manos',
    render: () => (
      <>
        <Fig caption="16 · el peor total"><Hand codes={['8♠', '8♥']} /></Fig>
        <Fig><Big>→</Big></Fig>
        <Fig caption="Mano 1"><Hand codes={['8♠', '3♦']} /></Fig>
        <Fig caption="Mano 2"><Hand codes={['8♥', 'K♣']} /></Fig>
      </>
    ),
  },
  surrender: {
    label: 'Rendirse: 16 contra un 10 de la banca, recuperas la mitad de la apuesta',
    render: () => (
      <>
        <Fig caption="Tu mano: 16"><Hand codes={['10♣', '6♠']} /></Fig>
        <Fig><Big>vs</Big></Fig>
        <Fig caption={<>Banca: 10 · <b>Rendirse</b>: recuperas la mitad</>}><Back rank="K" suit="♥" /></Fig>
      </>
    ),
  },
  insurance: {
    label: 'El seguro: con la banca mostrando un As, apuesta de la mitad que paga 2 a 1',
    render: () => (
      <>
        <Fig caption="Banca muestra As"><Back rank="A" suit="♠" /></Fig>
        <Fig caption="hasta la mitad de tu apuesta"><Big>Seguro</Big></Fig>
        <Fig caption={<>si tiene blackjack · <Ko>sin conteo, no lo tomes</Ko></>}><Big>2:1</Big></Fig>
      </>
    ),
  },
  'deck-count': {
    label: 'Cuánto mejora la partida para el jugador con menos barajas, frente a 8 barajas',
    render: () => (
      <Bars rows={[['1 baraja', 100, '+0,48 %'], ['2 barajas', 40, '+0,19 %'], ['4 barajas', 13, '+0,06 %'], ['6 barajas', 4, '+0,02 %'], ['8 barajas', 0, '0 %']]} />
    ),
  },
  'soft-17': {
    label: 'Soft 17 de la banca: con S17 se planta y con H17 pide',
    render: () => (
      <>
        <Fig caption="Banca: A + 6 = 17 blando"><Hand codes={['A♥', '6♣']} /></Fig>
        <Fig caption={<><Ok>S17</Ok> · se planta</>}><Big>S17</Big></Fig>
        <Fig caption={<><Ko>H17</Ko> · pide (+0,2 % para la casa)</>}><Big>H17</Big></Fig>
      </>
    ),
  },
  payout: {
    label: 'Pago del blackjack: con 10 fichas, 3:2 paga 15 y 6:5 paga 12',
    render: () => (
      <>
        <Fig caption="Apuestas 10"><Hand codes={['A♠', 'K♥']} /></Fig>
        <Fig caption={<><Ok>3:2</Ok> · cobras 15</>}><Big tone="ok">+15</Big></Fig>
        <Fig caption={<><Ko>6:5</Ko> · cobras 12 (+1,4 % para la casa)</>}><Big>+12</Big></Fig>
      </>
    ),
  },
  'table-options': {
    label: 'Cuánto cambian la ventaja las opciones de doblar, separar y rendirse',
    render: () => (
      <RuleList
        rows={[
          ['Sin doblar tras separar', '−0,14 %', false],
          ['Rendición tardía', '+0,07 %', true],
          ['Rendición temprana contra As', '+0,39 %', true],
          ['Separar hasta 4 manos', 'habitual'],
          ['Ases separados: una sola carta', 'habitual'],
        ]}
      />
    ),
  },
  'hole-card': {
    label: 'Carta oculta: en el juego americano la banca mira si tiene blackjack; en el europeo recibe la segunda carta al final',
    render: () => (
      <>
        <Fig caption={<>Americano · <Ok>la banca mira</Ok> si tiene blackjack</>}><Back rank="A" suit="♦" /></Fig>
        <Fig caption={<>Europeo · la segunda carta llega <Ko>al final</Ko></>}><Hand codes={['A♦']} /></Fig>
      </>
    ),
  },
  'house-rules': {
    label: 'Reglas por defecto de la mesa de esta plataforma',
    render: () => (
      <RuleList
        rows={[
          ['Barajas', '6'],
          ['Soft 17 de la banca', 'se planta (S17)'],
          ['Pago del blackjack', '3:2'],
          ['Doblar', 'dos cartas cualesquiera'],
          ['Doblar tras separar', 'sí'],
          ['Separar', 'hasta 4 manos'],
          ['Carta oculta', 'sí, la banca mira'],
          ['Seguro', 'sí'],
          ['Rendición', 'desactivada (configurable)'],
          ['Apuestas', '10 a 500 fichas'],
        ]}
      />
    ),
  },
  'deck-odds': {
    label: 'Probabilidad de blackjack y ventaja de la casa con 1, 2, 4, 6 y 8 barajas',
    render: () => <DeckOdds />,
    wide: true,
  },
  'strategy-grid': {
    label: 'Tabla completa de estrategia básica: manos duras, manos blandas y pares según la carta de la banca',
    render: () => <StrategyTable blocks={['hard', 'soft', 'pairs']} />,
    wide: true,
  },
  'strategy-hard': {
    label: 'Estrategia básica para manos duras, de 5–8 a 17–20',
    render: () => <StrategyTable blocks={['hard']} />,
    wide: true,
  },
  'strategy-soft': {
    label: 'Estrategia básica para manos blandas, de A,2 a A,9',
    render: () => <StrategyTable blocks={['soft']} />,
    wide: true,
  },
  'strategy-pairs': {
    label: 'Estrategia básica para pares, de 2,2 a A,A',
    render: () => <StrategyTable blocks={['pairs']} />,
    wide: true,
  },
  'surrender-spots': {
    label: 'Cuándo rendirse con rendición temprana y S17: 12 a 17 contra As, 14 a 16 contra 10 y 16 contra 9',
    render: () => (
      <>
        <Fig caption={<>13 vs As · <b>Rendirse</b></>}><Hand codes={['10♣', '3♠']} /></Fig>
        <Fig caption={<>15 vs 10 · <b>Rendirse</b></>}><Hand codes={['9♦', '6♥']} /></Fig>
        <Fig caption={<>8,8 vs 9 · <Ok>separar, no rendirse</Ok></>}><Hand codes={['8♠', '8♦']} /></Fig>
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
      <DivergingBars rows={[['Sin estrategia', -2, '−2,0 %'], ['Estrategia básica', -0.4, '−0,4 %'], ['Con conteo Hi-Lo', 1, '+1,0 %']]} />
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
