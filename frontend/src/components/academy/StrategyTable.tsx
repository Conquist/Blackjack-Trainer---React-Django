/*
 * Estrategia básica completa para 6 barajas, S17, blackjack 3:2, doblar con dos cartas cualesquiera,
 * doblar tras separar, rendición temprana y banca con carta oculta (reglas por defecto de
 * apps/game/rules.py). Es la de Wizard of Odds para 4-8 barajas y S17 con su rendición temprana, y
 * coincide con el motor de la mesa (lo comprueba backend/apps/game/tests/test_engine_strategy.py).
 */

const MOVES = {
  P: { label: 'Pedir', cls: 'bg-[#c9405a] text-white' },
  Pl: { label: 'Plantarse', cls: 'bg-[#2c8f5a] text-white' },
  D: { label: 'Doblar (si no se puede, pedir)', cls: 'bg-[#d9a227] text-[#1b1b1b]' },
  Dp: { label: 'Doblar (si no se puede, plantarse)', cls: 'bg-[#f0d78c] text-[#1b1b1b]' },
  S: { label: 'Separar', cls: 'bg-[#3b6fd8] text-white' },
  R: { label: 'Rendirse (si no se puede, pedir)', cls: 'bg-[#5a6f80] text-white' },
  Rpl: { label: 'Rendirse (si no se puede, plantarse)', cls: 'bg-[#8a9aa8] text-[#1b1b1b]' },
  RS: { label: 'Rendirse (si no se puede, separar)', cls: 'bg-[#3d4f8c] text-white' },
} as const

type Move = keyof typeof MOVES

const UPCARDS = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'A']

const row = (hand: string, moves: string): [string, Move[]] => [hand, moves.split(' ') as Move[]]

const STRATEGY = {
  hard: {
    title: 'Manos duras',
    rows: [
      row('5–7', 'P P P P P P P P P R'),
      row('8', 'P P P P P P P P P P'),
      row('9', 'P D D D D P P P P P'),
      row('10', 'D D D D D D D D P P'),
      row('11', 'D D D D D D D D D P'),
      row('12', 'P P Pl Pl Pl P P P P R'),
      row('13', 'Pl Pl Pl Pl Pl P P P P R'),
      row('14', 'Pl Pl Pl Pl Pl P P P R R'),
      row('15', 'Pl Pl Pl Pl Pl P P P R R'),
      row('16', 'Pl Pl Pl Pl Pl P P R R R'),
      row('17', 'Pl Pl Pl Pl Pl Pl Pl Pl Pl Rpl'),
      row('18–20', 'Pl Pl Pl Pl Pl Pl Pl Pl Pl Pl'),
    ],
  },
  soft: {
    title: 'Manos blandas',
    rows: [
      row('A,2', 'P P P D D P P P P P'),
      row('A,3', 'P P P D D P P P P P'),
      row('A,4', 'P P D D D P P P P P'),
      row('A,5', 'P P D D D P P P P P'),
      row('A,6', 'P D D D D P P P P P'),
      row('A,7', 'Pl Dp Dp Dp Dp Pl Pl P P P'),
      row('A,8', 'Pl Pl Pl Pl Pl Pl Pl Pl Pl Pl'),
      row('A,9', 'Pl Pl Pl Pl Pl Pl Pl Pl Pl Pl'),
    ],
  },
  pairs: {
    title: 'Pares',
    rows: [
      row('2,2', 'S S S S S S P P P P'),
      row('3,3', 'S S S S S S P P P R'),
      row('4,4', 'P P P S S P P P P P'),
      row('5,5', 'D D D D D D D D P P'),
      row('6,6', 'S S S S S P P P P R'),
      row('7,7', 'S S S S S S P P R R'),
      row('8,8', 'S S S S S S S S RS RS'),
      row('9,9', 'S S S S S Pl S S Pl Pl'),
      row('10,10', 'Pl Pl Pl Pl Pl Pl Pl Pl Pl Pl'),
      row('A,A', 'S S S S S S S S S S'),
    ],
  },
}

export type StrategyBlock = keyof typeof STRATEGY

const VARIANT =
  'Tabla para: 6 barajas · la banca se planta con 17 blando (S17) · blackjack 3:2 · doblar con dos cartas ' +
  'cualesquiera · doblar tras separar · rendición temprana · la banca mira si tiene blackjack'

function Block({ block }: { block: StrategyBlock }) {
  const { title, rows } = STRATEGY[block]
  return (
    <table className="border-separate border-spacing-[3px] font-mono text-[0.72rem] font-bold">
      <caption className="pb-1 text-left font-sans text-[0.8rem] font-semibold text-felt-ink">{title}</caption>
      <thead>
        <tr>
          <td />
          {UPCARDS.map((u) => (
            <th key={u} scope="col" className="h-[22px] w-7 font-bold opacity-70">
              {u}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map(([hand, moves]) => (
          <tr key={hand}>
            <th scope="row" className="pr-1 text-right font-bold whitespace-nowrap opacity-70">
              {hand}
            </th>
            {moves.map((m, i) => (
              <td key={i} className={`h-[26px] w-7 rounded text-center ${MOVES[m].cls}`}>
                {m}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  )
}

/** Tabla de estrategia básica: los bloques pedidos, la variante de reglas y la leyenda. */
export function StrategyTable({ blocks }: { blocks: StrategyBlock[] }) {
  return (
    <div className="grid w-full justify-items-center gap-4">
      <p className="max-w-[70ch] text-center text-[0.8rem] font-semibold">{VARIANT}</p>
      <div className="flex max-w-full flex-wrap items-start justify-center gap-x-6 gap-y-4 overflow-x-auto">
        {blocks.map((b) => (
          <Block key={b} block={b} />
        ))}
      </div>
      <ul aria-label="Leyenda" className="flex flex-wrap justify-center gap-x-4 gap-y-1.5 text-[0.78rem]">
        {(Object.keys(MOVES) as Move[]).map((m) => (
          <li key={m}>
            <i className={`mr-1.5 inline-block size-2.5 rounded-[2px] align-[-1px] ${MOVES[m].cls}`} />
            {m} {MOVES[m].label}
          </li>
        ))}
      </ul>
      <p className="max-w-[70ch] text-center text-[0.76rem] opacity-75">
        Las R son de rendición temprana, antes de que la banca mire si tiene blackjack. Si ya ha mirado (rendición
        tardía), ríndete solo con 16 contra 9, 10 o As y con 15 contra 10; en las demás, haz la segunda opción.
      </p>
      <p className="max-w-[70ch] text-center text-[0.76rem] opacity-75">
        En las mesas H17 (la banca pide con 17 blando), las más comunes, cambian cuatro casillas: lo tienes en «S17 y H17».
      </p>
    </div>
  )
}
