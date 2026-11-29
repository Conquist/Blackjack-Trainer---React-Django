import { Route, Routes } from 'react-router-dom'
import { GuestOnly, RequireAuth } from './auth/RequireAuth'
import { AppLayout } from './components/layout/AppLayout'
import { ActivatePage } from './pages/ActivatePage'
import { CheckEmailPage } from './pages/CheckEmailPage'
import { ForgotPasswordPage } from './pages/ForgotPasswordPage'
import { HomePage } from './pages/HomePage'
import { LearnPage } from './pages/LearnPage'
import { LoginPage } from './pages/LoginPage'
import { NotFoundPage } from './pages/NotFoundPage'
import { PlayPage } from './pages/PlayPage'
import { ProgressPage } from './pages/ProgressPage'
import { RegisterPage } from './pages/RegisterPage'
import { ResetPasswordPage } from './pages/ResetPasswordPage'
import { TrainPage } from './pages/TrainPage'

export function AppRoutes() {
  return (
    <Routes>
      <Route element={<GuestOnly />}>
        <Route path="login" element={<LoginPage />} />
        <Route path="registro" element={<RegisterPage />} />
      </Route>
      {/* Enlaces de los emails: se abren con o sin sesión y sin esperar a comprobarla. */}
      <Route path="revisa-tu-correo" element={<CheckEmailPage />} />
      <Route path="activar/:token" element={<ActivatePage />} />
      <Route path="recuperar" element={<ForgotPasswordPage />} />
      <Route path="restablecer/:uid/:token" element={<ResetPasswordPage />} />
      <Route element={<RequireAuth />}>
        <Route element={<AppLayout />}>
          <Route index element={<HomePage />} />
          <Route path="jugar" element={<PlayPage />} />
          <Route path="aprender/:slug?" element={<LearnPage />} />
          <Route path="entrenar" element={<TrainPage />} />
          <Route path="progresar" element={<ProgressPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Route>
    </Routes>
  )
}
