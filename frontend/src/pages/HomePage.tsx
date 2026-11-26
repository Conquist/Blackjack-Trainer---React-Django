import { Link } from 'react-router-dom'
import { api } from '../api/client'
import { PageHeader } from '../components/PageHeader'
import { useApi } from '../hooks/useApi'

const pillars = [
  { n: '01', to: '/jugar', title: 'Jugar', text: 'Blackjack contra la banca con reglas configurables y saldo virtual.' },
  { n: '02', to: '/aprender', title: 'Aprender', text: 'Academia por niveles: de las reglas básicas al conteo de cartas.' },
  { n: '03', to: '/entrenar', title: 'Entrenar', text: 'Hi-Lo, Running Count, True Count y ejercicios de velocidad.' },
  { n: '04', to: '/progresar', title: 'Progresar', text: 'Estadísticas, errores frecuentes y evolución del aprendizaje.' },
]

function ApiStatus() {
  const health = useApi(api.health)
  const dot =
    health.status === 'success' ? 'bg-good' : health.status === 'error' ? 'bg-bad' : 'bg-warn animate-pulse'
  const label =
    health.status === 'success'
      ? `Conectado a ${health.data.app}`
      : health.status === 'error'
        ? 'Sin conexión con la API. ¿Está arrancado Django en el puerto 8000?'
        : 'Conectando con la API…'

  return (
    <div className="panel flex items-center gap-3 py-3">
      <span className={`size-2.5 flex-none rounded-full ${dot}`} />
      <span className="text-sm">{label}</span>
    </div>
  )
}

export function HomePage() {
  return (
    <>
      <PageHeader
        eyebrow="Bienvenido"
        title="Aprende a jugar, entiende la estrategia y cuenta cartas"
        intro="Una plataforma para practicar blackjack con saldo virtual y dominar la estrategia matemática del juego."
      />
      <ApiStatus />
      <div className="mt-6 grid gap-4 sm:grid-cols-2">
        {pillars.map((p) => (
          <Link key={p.to} to={p.to} className="panel block transition-colors hover:bg-surface-2">
            <span className="num text-[0.78rem] font-bold text-felt">{p.n}</span>
            <h3 className="mt-1 text-[1.08rem] font-bold">{p.title}</h3>
            <p className="mt-1 text-muted">{p.text}</p>
          </Link>
        ))}
      </div>
    </>
  )
}
