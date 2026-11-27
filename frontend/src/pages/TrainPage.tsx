import { useState } from 'react'
import type { TrainingMode } from '../api/types'
import { PageHeader } from '../components/PageHeader'
import { RunningCountDrill } from '../components/train/RunningCountDrill'
import { DEFAULT_SETTINGS } from '../components/train/settings'
import { SettingsPanel } from '../components/train/SettingsPanel'
import { StrategyDrill } from '../components/train/StrategyDrill'
import { TrueCountDrill } from '../components/train/TrueCountDrill'
import { TrueCountPanel } from '../components/train/TrueCountPanel'

const MODES: { mode: TrainingMode; title: string; text: string; pill: string }[] = [
  { mode: 'running_count', title: 'Running Count', text: 'Cartas una a una; al final, el conteo.', pill: 'Hi-Lo' },
  { mode: 'true_count', title: 'True Count', text: 'Divide el RC entre las barajas que quedan.', pill: 'Conversión' },
  { mode: 'basic_strategy', title: 'Estrategia básica', text: 'Mano y carta de la banca: decide rápido.', pill: 'Según tus reglas' },
]

export function TrainPage() {
  const [mode, setMode] = useState<TrainingMode>('running_count')
  const [settings, setSettings] = useState(DEFAULT_SETTINGS)

  // Con otros ajustes, el ejercicio se vuelve a montar: empieza de cero y con otra sesión.
  const drill = {
    running_count: <RunningCountDrill key={JSON.stringify(settings.running_count)} settings={settings.running_count} />,
    true_count: <TrueCountDrill key={JSON.stringify(settings.true_count)} settings={settings.true_count} />,
    basic_strategy: <StrategyDrill key={JSON.stringify(settings.basic_strategy)} settings={settings.basic_strategy} />,
  }[mode]

  return (
    <>
      <PageHeader
        eyebrow="Entrenar"
        title="Ejercicios"
        intro="Elige un ejercicio y ajusta la dificultad. Cada intento se guarda con su acierto y su tiempo."
      />
      <div role="group" aria-label="Ejercicios" className="mb-5 grid gap-4 sm:grid-cols-3">
        {MODES.map((m) => {
          const active = m.mode === mode
          return (
            <button
              key={m.mode}
              type="button"
              aria-pressed={active}
              onClick={() => setMode(m.mode)}
              className={`panel grid content-start gap-2 border text-left transition-colors ${active ? 'border-felt' : 'border-transparent hover:border-line'}`}
            >
              <span className="font-display text-[1.1rem] font-bold">{m.title}</span>
              <span className="text-[0.9rem] text-muted">{m.text}</span>
              <span className="flex flex-wrap gap-2">
                <span className="inline-flex items-center rounded-full bg-surface-2 px-[9px] py-[3px] text-[0.75rem] font-semibold text-muted">
                  {m.pill}
                </span>
              </span>
            </button>
          )
        })}
      </div>
      <div className="grid items-start gap-5 min-[900px]:grid-cols-[minmax(0,1fr)_280px]">
        {drill}
        <aside className="grid gap-4">
          <SettingsPanel mode={mode} settings={settings} onChange={setSettings} />
          <TrueCountPanel />
        </aside>
      </div>
    </>
  )
}
