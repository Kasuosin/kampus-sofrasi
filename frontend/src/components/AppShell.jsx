import { NavLink, useNavigate } from 'react-router-dom'

import { useAuth } from '../context/AuthContext'
import { ROLE_LABEL } from '../utils/roles'

const NAV = {
  // "Destek" etiketi bilinçli olarak geneldir: QR gösterilirken ekrana bakan görevli,
  // öğrencinin Askıda Öğün kullandığını menüden çıkaramasın.
  student: [
    ['/ogrenci', 'Bugünün fırsatları'],
    ['/ogrenci/destek', 'Destek'],
  ],
}

/** Giriş yapılmış sayfaların ortak çerçevesi: üst çubuk + rol menüsü + çıkış. */
export default function AppShell({ title, children, wide = false }) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const links = NAV[user.role] || []

  async function handleLogout() {
    await logout()
    navigate('/giris', { replace: true })
  }

  const width = wide ? 'max-w-6xl' : 'max-w-4xl'
  return (
    <div className="min-h-screen bg-gray-50 print:bg-white">
      <header className="border-b border-gray-200 bg-white print:hidden">
        <div className={`mx-auto flex ${width} items-center justify-between gap-4 px-4 py-3`}>
          <div className="flex items-center gap-3">
            <img src="/deu-logo.png" alt="Dokuz Eylül Üniversitesi logosu" className="h-10 w-auto" />
            <div>
              <p className="text-xs font-semibold uppercase tracking-wide text-brand-600">
                Kampüs Sofrası
              </p>
              <p className="text-sm text-gray-700">
                {user.display_name} · <span className="text-gray-500">{ROLE_LABEL[user.role]}</span>
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="rounded-lg border border-gray-300 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50"
          >
            Çıkış
          </button>
        </div>
        {links.length > 0 && (
          <nav aria-label="Ana menü" className={`mx-auto flex ${width} gap-1 px-4`}>
            {links.map(([to, label]) => (
              <NavLink
                key={to}
                to={to}
                end
                className={({ isActive }) =>
                  `-mb-px border-b-2 px-3 py-2 text-sm font-semibold ${
                    isActive ? 'border-brand-600 text-brand-700' : 'border-transparent text-gray-500 hover:text-gray-800'
                  }`
                }
              >
                {label}
              </NavLink>
            ))}
          </nav>
        )}
      </header>
      <main className={`mx-auto ${width} p-4`}>
        <h1 className="mb-4 text-2xl font-bold text-gray-900 print:hidden">{title}</h1>
        {children}
      </main>
    </div>
  )
}
