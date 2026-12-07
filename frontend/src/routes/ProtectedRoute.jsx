import { Navigate, Outlet, useLocation } from 'react-router-dom'

import Spinner from '../components/Spinner'
import { useAuth } from '../context/AuthContext'
import { homeForRole } from '../utils/roles'

/**
 * Giriş yapılmamışsa giriş sayfasına, rol uygun değilse kullanıcının kendi ana sayfasına yönlendirir.
 * NOT: Bu yalnızca arayüz kolaylığıdır; asıl yetki kontrolü backend'de her istekte yapılır.
 */
export default function ProtectedRoute({ roles }) {
  const { user, status } = useAuth()
  const location = useLocation()

  if (status === 'loading') return <Spinner fullScreen />
  if (status !== 'authenticated') {
    return <Navigate to="/giris" replace state={{ from: location.pathname }} />
  }
  if (roles && !roles.includes(user.role)) {
    return <Navigate to={homeForRole(user.role)} replace />
  }
  return <Outlet />
}
