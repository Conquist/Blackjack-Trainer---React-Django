import { useState } from 'react'
import { api } from '../api/client'
import type { ExerciseProgress, TrainingProgress } from '../api/types'
import { PageHeader } from '../components/PageHeader'
import { BalanceSection } from '../components/progress/BalanceSection'
import { ResetStats } from '../components/progress/ResetStats'
import { ExerciseSection, Kpi } from '../components/progress/ExerciseSection'
import { chartLabel, percent, plural, seconds, shortDate } from '../components/progress/format'
import { PERCENT_SCALE, timeScale } from '../components/progress/scales'
import { SessionChart } from '../components/progress/SessionChart'
import { SPEEDS, speedLabel } from '../components/train/speeds'
import { useApi } from '../hooks/useApi'

const NO_DATA = '—'

function RunningCountSection({ data }: { data: TrainingProgress['running_count'] }) {
  const sessions = data.recent_sessions
  return (
    <ExerciseSection
      title="Running Count"
      intro="Aciertos según la velocidad a la que salen las cartas."
      empty={data.attempts === 0}
      kpis={data.by_speed.map((s) => (
        <Kpi
          key={s.speed}
          label={speedLabel(s.speed)}
          value={s.accuracy === null ? NO_DATA : percent(s.accuracy)}
          detail={s.accuracy === null ? 'Sin intentos' : `${s.correct} de ${s.attempts} aciertos`}
        />
      ))}
      chartTitle="Aciertos por tanda"
      chart={
        sessions.length > 0 && (
          <SessionChart
            label={chartLabel('Aciertos', sessions.map((s) => percent(s.accuracy!)))}
            scale={PERCENT_SCALE}
            points={sessions.map((s) => ({
              value: s.accuracy!,
              date: shortDate(s.started_at),
              title: `${shortDate(s.started_at)} · ${SPEEDS[s.speed].name} · ${percent(s.accuracy!)} (${s.correct} de ${s.attempts})`,
            }))}
          />
        )
      }
    />
  )
}

function TrueCountSection({ data }: { data: ExerciseProgress }) {
  const sessions = data.recent_sessions
  const times = sessions.map((s) => s.avg_response_ms!)
  return (
    <ExerciseSection
      title="True Count"
      intro="Lo que tardas en pasar del Running Count al True Count."
      empty={data.attempts === 0}
      kpis={
        <Kpi
          label="Tiempo medio de respuesta"
          value={data.avg_response_ms === null ? NO_DATA : seconds(data.avg_response_ms)}
          detail={plural(data.attempts, 'intento', 'intentos')}
        />
      }
      chartTitle="Tiempo medio por tanda"
      chart={
        sessions.length > 0 && (
          <SessionChart
            label={chartLabel('Tiempo medio', times.map(seconds))}
            scale={timeScale(times)}
            points={sessions.map((s) => ({
              value: s.avg_response_ms!,
              date: shortDate(s.started_at),
              title: `${shortDate(s.started_at)} · ${seconds(s.avg_response_ms!)} (${plural(s.attempts, 'intento', 'intentos')})`,
            }))}
          />
        )
      }
    />
  )
}

function StrategySection({ data }: { data: ExerciseProgress }) {
  const sessions = data.recent_sessions
  return (
    <ExerciseSection
      title="Estrategia básica"
      intro="Primera decisión con dos cartas, según las reglas de cada tanda."
      empty={data.attempts === 0}
      kpis={
        <Kpi
          label="Aciertos"
          value={data.accuracy === null ? NO_DATA : percent(data.accuracy)}
          detail={`${data.correct} de ${plural(data.attempts, 'mano', 'manos')}`}
        />
      }
      chartTitle="Aciertos por tanda"
      chart={
        sessions.length > 0 && (
          <SessionChart
            label={chartLabel('Aciertos', sessions.map((s) => percent(s.accuracy!)))}
            scale={PERCENT_SCALE}
            points={sessions.map((s) => ({
              value: s.accuracy!,
              date: shortDate(s.started_at),
              title: `${shortDate(s.started_at)} · ${percent(s.accuracy!)} (${s.correct} de ${s.attempts})`,
            }))}
          />
        )
      }
    />
  )
}

function ProgressContent() {
  const state = useApi(api.progress.training)

  return (
    <>
      <div className="mb-5">
        <BalanceSection />
      </div>
      {state.status === 'loading' && <p className="text-muted">Cargando tus estadísticas…</p>}
      {state.status === 'error' && (
        <p role="alert" className="panel text-bad">
          {state.error}
        </p>
      )}
      {state.status === 'success' && (
        <div className="grid gap-5">
          <RunningCountSection data={state.data.running_count} />
          <TrueCountSection data={state.data.true_count} />
          <StrategySection data={state.data.basic_strategy} />
        </div>
      )}
    </>
  )
}

export function ProgressPage() {
  // Al borrar las estadísticas se vuelve a montar el contenido para que pida los datos de nuevo.
  const [version, setVersion] = useState(0)
  const [cleared, setCleared] = useState(false)

  return (
    <>
      <PageHeader
        eyebrow="Progresar"
        title="Tu progreso"
        intro="Tus ganancias en la mesa desde la última recarga y los aciertos y tiempos de tus ejercicios de Entrenar. En las gráficas de los ejercicios, cada punto es una tanda: lo que haces en un ejercicio hasta que cambias de ejercicio o de ajustes."
      />
      <ResetStats
        onDone={() => {
          setVersion((v) => v + 1)
          setCleared(true)
        }}
      />
      <p role="status" className="mb-3 text-[0.9rem] text-good empty:hidden">
        {cleared ? 'Estadísticas borradas.' : ''}
      </p>
      <ProgressContent key={version} />
    </>
  )
}
