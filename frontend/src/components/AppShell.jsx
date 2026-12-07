import { useNavigate } from 'react-router-dom'

import { useAuth } from '../context/AuthContext'
import { ROLE_LABEL } from '../utils/roles'

/** Giriş yapılmış sayfaların ortak çerçevesi: üst çubuk + çıkış. */
export default function AppShell({ title, children }) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  async function handleLogout() {
    await logout()
    navigate('/giris', { replace: true })
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="border-b border-gray-200 bg-white">
        <div className="mx-auto flex max-w-4xl items-center justify-between gap-4 px-4 py-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-brand-600">
              Yemek Dayanışma Ağı
            </p>
            <p className="text-sm text-gray-700">
              {user.display_name} · <span className="text-gray-500">{ROLE_LABEL[user.role]}</span>
            </p>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="rounded-lg border border-gray-300 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50"
          >
            Çıkış
          </button>
        </div>
      </header>
      <main className="mx-auto max-w-4xl p-4">
        <h1 className="mb-4 text-2xl font-bold text-gray-900">{title}</h1>
        {children}
      </main>
    </div>
  )
}
