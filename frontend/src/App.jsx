import { Route, Routes } from 'react-router-dom'

import HomePage from './pages/HomePage'
import NotFoundPage from './pages/NotFoundPage'

/**
 * Rota yapısı (planlanan):
 *   /giris, /kayit, /dogrula         -> pages/auth      (S1)
 *   /ogrenci/...                     -> pages/student   (S2-S4, rol: student)
 *   /gorevli/...                     -> pages/staff     (S2-S3, rol: staff)
 *   /yonetici/...                    -> pages/admin     (S4-S5, rol: admin)
 * Rol korumalı rotalar routes/ProtectedRoute.jsx ile S1'de eklenecek.
 */
export default function App() {
  return (
    <Routes>
      <Route path="/" element={<HomePage />} />
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  )
}
