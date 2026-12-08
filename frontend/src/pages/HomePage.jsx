import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import { getApiHealth, getDbHealth } from '../api/health'
import StatusBadge from '../components/StatusBadge'

/** Sistem durumu sayfası (/durum): API ve veritabanının çalışıp çalışmadığını gösterir. */
export default function HomePage() {
  const [api, setApi] = useState('loading')
  const [db, setDb] = useState({ state: 'loading', version: null })

  useEffect(() => {
    getApiHealth()
      .then(() => setApi('ok'))
      .catch(() => setApi('error'))
    getDbHealth()
      .then((d) => setDb({ state: 'ok', version: d.server_version }))
      .catch(() => setDb({ state: 'error', version: null }))
  }, [])

  return (
    <main className="mx-auto flex min-h-screen max-w-2xl flex-col justify-center gap-8 p-6">
      <header>
        <img src="/deu-logo.png" alt="Dokuz Eylül Üniversitesi logosu" className="mb-4 h-20 w-auto" />
        <p className="text-sm font-semibold uppercase tracking-wide text-brand-600">
          Dokuz Eylül Üniversitesi
        </p>
        <h1 className="mt-1 text-3xl font-bold text-gray-900">
          Kampüs Sofrası
        </h1>
        <p className="mt-2 text-gray-600">
          Bu sayfa sistem bileşenlerinin çalışıp çalışmadığını gösterir. Uygulamayı kullanmak için{' '}
          <Link to="/giris" className="font-semibold text-brand-600 underline">
            giriş yapın
          </Link>
          .
        </p>
      </header>

      <section className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
        <h2 className="mb-4 font-semibold text-gray-800">Sistem durumu</h2>
        <dl className="space-y-3">
          <div className="flex items-center justify-between">
            <dt className="text-gray-700">Backend API</dt>
            <dd data-testid="api-status">
              <StatusBadge state={api} />
            </dd>
          </div>
          <div className="flex items-center justify-between">
            <dt className="text-gray-700">
              PostgreSQL {db.version && <span className="text-gray-400">({db.version})</span>}
            </dt>
            <dd data-testid="db-status">
              <StatusBadge state={db.state} />
            </dd>
          </div>
        </dl>
      </section>
    </main>
  )
}
