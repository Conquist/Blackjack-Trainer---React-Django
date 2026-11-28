import type {
  RunningCountSettings,
  StrategySettings,
  SurrenderMode,
  TrainingMode,
  TrueCountSettings,
} from '../../api/types'
import { SURRENDER_NAMES } from '../play/format'
import type { DrillSettings } from './settings'
import { SPEED_LEVELS, speedInterval, speedLabel } from './speeds'

function Select({
  label,
  value,
  options,
  onChange,
}: {
  label: string
  value: string
  options: [string, string][]
  onChange: (value: string) => void
}) {
  return (
    <label className="grid gap-1.5 text-[0.88rem] text-muted">
      {label}
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="rounded-card border border-line bg-surface p-2 text-ink"
      >
        {options.map(([v, text]) => (
          <option key={v} value={v}>
            {text}
          </option>
        ))}
      </select>
    </label>
  )
}

const yesNo = (yes: string): [string, string][] => [
  ['true', yes],
  ['false', 'No'],
]

/** Panel «Ajustes» de la maqueta: lo que se puede elegir en cada ejercicio. */
export function SettingsPanel({
  mode,
  settings,
  onChange,
}: {
  mode: TrainingMode
  settings: DrillSettings
  onChange: (settings: DrillSettings) => void
}) {
  const rc = settings.running_count
  const tc = settings.true_count
  const bs = settings.basic_strategy
  const setRc = (patch: Partial<RunningCountSettings>) => onChange({ ...settings, running_count: { ...rc, ...patch } })
  const setTc = (patch: Partial<TrueCountSettings>) => onChange({ ...settings, true_count: { ...tc, ...patch } })
  const setBs = (patch: Partial<StrategySettings>) => onChange({ ...settings, basic_strategy: { ...bs, ...patch } })

  return (
    <section aria-labelledby="drill-settings-title" className="panel grid gap-3">
      <h3 id="drill-settings-title" className="text-lg font-bold">
        Ajustes
      </h3>
      {mode === 'running_count' && (
        <>
          <Select
            label="Velocidad"
            value={String(rc.speed_ms)}
            options={SPEED_LEVELS.map((level) => [String(speedInterval(level)), speedLabel(level)])}
            onChange={(v) => setRc({ speed_ms: Number(v) })}
          />
          <Select
            label="Cartas"
            value={String(rc.cards)}
            options={['8', '12', '20'].map((n) => [n, n])}
            onChange={(v) => setRc({ cards: Number(v) })}
          />
        </>
      )}
      {mode === 'true_count' && (
        <Select
          label="Barajas del zapato"
          value={String(tc.decks)}
          options={['2', '6', '8'].map((n) => [n, `${n} barajas`])}
          onChange={(v) => setTc({ decks: Number(v) })}
        />
      )}
      {mode === 'basic_strategy' && (
        <>
          <Select
            label="Barajas"
            value={String(bs.decks)}
            options={['1', '2', '6', '8'].map((n) => [n, n])}
            onChange={(v) => setBs({ decks: Number(v) })}
          />
          <Select
            label="Banca con soft 17"
            value={String(bs.dealer_hits_soft_17)}
            options={[
              ['false', 'Se planta (S17)'],
              ['true', 'Pide (H17)'],
            ]}
            onChange={(v) => setBs({ dealer_hits_soft_17: v === 'true' })}
          />
          <Select
            label="Doblar tras dividir"
            value={String(bs.double_after_split)}
            options={yesNo('Sí (DAS)')}
            onChange={(v) => setBs({ double_after_split: v === 'true' })}
          />
          <Select
            label="Rendición"
            value={bs.surrender}
            options={Object.entries(SURRENDER_NAMES)}
            onChange={(v) => setBs({ surrender: v as SurrenderMode })}
          />
        </>
      )}
    </section>
  )
}
