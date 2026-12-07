import AppShell from '../components/AppShell'
import { useAuth } from '../context/AuthContext'

/**
 * S1 itibarıyla rol ana sayfaları YER TUTUCUDUR. Asıl ekranlar ilgili sprintlerde eklenecek
 * (dok. §19). Burada yalnızca oturum ve rol yönlendirmesinin çalıştığı gösterilir.
 */
function Placeholder({ items }) {
  return (
    <div className="rounded-xl border border-dashed border-gray-300 bg-white p-6">
      <p className="font-medium text-gray-800">Bu ekran henüz geliştirilmedi.</p>
      <ul className="mt-3 list-inside list-disc text-sm text-gray-600">
        {items.map((i) => (
          <li key={i}>{i}</li>
        ))}
      </ul>
    </div>
  )
}

export function StudentHomePage() {
  const { user } = useAuth()
  return (
    <AppShell title={`Merhaba, ${user.display_name.split(' ')[0]}`}>
      <Placeholder
        items={[
          'S2: Aktif ilanlar ve %60 indirimli rezervasyon',
          'S3: Rezervasyon QR kodu',
          'S4: Askıda Öğün başvurusu ve kullanımı',
        ]}
      />
    </AppShell>
  )
}

export function StaffHomePage() {
  return (
    <AppShell title="Yemekhane paneli">
      <Placeholder items={['S2: Kalan porsiyon ilanı oluşturma', 'S3: QR okuma ve teslimat takibi']} />
    </AppShell>
  )
}

export function AdminHomePage() {
  return (
    <AppShell title="Yönetim paneli">
      <Placeholder
        items={[
          'S1 (yalnızca API): Öğrenci listesi CSV içe aktarma — POST /api/v1/admin/registry/import',
          'S4: Kullanıcı, yemekhane, sponsor ve başvuru yönetimi',
          'S5: İstatistik ve suistimal kontrolleri',
        ]}
      />
    </AppShell>
  )
}
