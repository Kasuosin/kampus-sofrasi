import { Suspense, lazy } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'

import Spinner from './components/Spinner'
import { useAuth } from './context/AuthContext'
import LoginPage from './pages/auth/LoginPage'
import { PasswordResetConfirmPage, PasswordResetRequestPage } from './pages/auth/PasswordResetPages'
import RegisterPage from './pages/auth/RegisterPage'
import VerifyEmailPage from './pages/auth/VerifyEmailPage'
import HomePage from './pages/HomePage'
import NotFoundPage from './pages/NotFoundPage'
import StaffHomePage from './pages/staff/StaffHomePage'
import StudentHomePage from './pages/student/StudentHomePage'
import SupportPage from './pages/student/SupportPage'
import ProtectedRoute from './routes/ProtectedRoute'
import { homeForRole } from './utils/roles'

// Yönetim paneli yalnızca yöneticiler açtığında indirilir (öğrenci paketini küçük tutar)
const AdminPage = lazy(() => import('./pages/admin/AdminPage'))

function RootRedirect() {
  const { status, user } = useAuth()
  if (status === 'loading') return <Spinner fullScreen />
  return <Navigate to={status === 'authenticated' ? homeForRole(user.role) : '/giris'} replace />
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<RootRedirect />} />
      <Route path="/giris" element={<LoginPage />} />
      <Route path="/kayit" element={<RegisterPage />} />
      <Route path="/dogrula" element={<VerifyEmailPage />} />
      <Route path="/parola-sifirla" element={<PasswordResetRequestPage />} />
      <Route path="/parola-sifirla/dogrula" element={<PasswordResetConfirmPage />} />
      <Route path="/durum" element={<HomePage />} />

      <Route element={<ProtectedRoute roles={['student']} />}>
        <Route path="/ogrenci" element={<StudentHomePage />} />
        <Route path="/ogrenci/destek" element={<SupportPage />} />
      </Route>
      <Route element={<ProtectedRoute roles={['staff']} />}>
        <Route path="/gorevli" element={<StaffHomePage />} />
      </Route>
      <Route element={<ProtectedRoute roles={['admin']} />}>
        <Route
          path="/yonetici"
          element={
            <Suspense fallback={<Spinner fullScreen />}>
              <AdminPage />
            </Suspense>
          }
        />
      </Route>

      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  )
}
