import AppShell from '../components/AppShell'

/**
 * Yönetici ana sayfası S2 itibarıyla YER TUTUCUDUR. Yönetim ekranları S4'te eklenecek (dok. §19).
 * Aşağıdaki işlemler şimdilik yalnızca API üzerinden yapılabilir.
 */
export function AdminHomePage() {
  const items = [
    'Öğrenci listesi CSV içe aktarma — POST /api/v1/admin/registry/import',
    'Yemekhane ekleme/düzenleme/pasifleştirme — /api/v1/admin/cafeterias',
    'Görevli ataması — PUT/DELETE /api/v1/admin/cafeterias/{id}/staff/{user_id}',
    'Sistem ayarları (limitler, indirim, porsiyon ağırlığı) — GET/PATCH /api/v1/admin/settings',
  ]
  return (
    <AppShell title="Yönetim paneli">
      <div className="rounded-xl border border-dashed border-gray-300 bg-white p-6">
        <p className="font-medium text-gray-800">Yönetim ekranları S4 sprintinde eklenecek.</p>
        <p className="mt-1 text-sm text-gray-600">Şu an API üzerinden kullanılabilen işlemler:</p>
        <ul className="mt-3 list-inside list-disc text-sm text-gray-600">
          {items.map((i) => (
            <li key={i}>{i}</li>
          ))}
        </ul>
      </div>
    </AppShell>
  )
}
