import { Link } from 'react-router-dom'
import { PageHeader } from '../components/PageHeader'

export function NotFoundPage() {
  return (
    <>
      <PageHeader eyebrow="Error 404" title="Esta página no existe" />
      <Link to="/" className="btn-primary">Volver al inicio</Link>
    </>
  )
}
