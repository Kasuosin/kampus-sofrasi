import { lazy, Suspense } from 'react'
import { useSearchParams } from 'react-router-dom'

import AppShell from '../../components/AppShell'
import Spinner from '../../components/Spinner'
import ApplicationsTab from './ApplicationsTab'
import AuditTab from './AuditTab'
import CafeteriasTab from './CafeteriasTab'
import OverviewTab from './OverviewTab'
import PoolTab from './PoolTab'
import SettingsTab from './SettingsTab'
import UsersTab from './UsersTab'

// Grafik kütüphanesi (Recharts) yalnızca Raporlar sekmesi açıldığında yüklenir
const ReportsTab = lazy(() => import('./ReportsTab'))

const TABS = [
  ['ozet', 'Özet', OverviewTab],
  ['raporlar', 'Raporlar', ReportsTab],
  ['basvurular', 'Başvurular', ApplicationsTab],
  ['havuz', 'Askıda Öğün havuzu', PoolTab],
  ['yemekhaneler', 'Yemekhaneler', CafeteriasTab],
  ['kullanicilar', 'Kullanıcılar', UsersTab],
  ['ayarlar', 'Ayarlar', SettingsTab],
  ['gecmis', 'İşlem geçmişi', AuditTab],
]

/** Yönetim paneli. Sekme adresi (?sekme=) paylaşılabilir/yenilenebilir. */
export default function AdminPage() {
  const [params, setParams] = useSearchParams()
  const current = TABS.find(([key]) => key === params.get('sekme')) || TABS[0]
  const Tab = current[2]

  return (
    <AppShell title="Yönetim paneli" wide>
      <div role="tablist" aria-label="Yönetim bölümleri" className="mb-5 flex gap-1 overflow-x-auto border-b border-gray-200 print:hidden">
        {TABS.map(([key, label]) => (
          <button
            key={key}
            type="button"
            role="tab"
            aria-selected={current[0] === key}
            onClick={() => setParams({ sekme: key })}
            className={`-mb-px whitespace-nowrap border-b-2 px-3 py-2 text-sm font-semibold ${
              current[0] === key ? 'border-brand-600 text-brand-700' : 'border-transparent text-gray-500 hover:text-gray-800'
            }`}
          >
            {label}
          </button>
        ))}
      </div>
      <Suspense fallback={<Spinner />}>
        <Tab key={current[0]} />
      </Suspense>
    </AppShell>
  )
}
