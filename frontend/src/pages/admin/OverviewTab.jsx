import { useCallback, useEffect, useState } from 'react'

import { getOverview } from '../../api/admin'
import { formatTL } from '../../utils/format'
import { Card, LoadState, Stat, Table, Td } from './common'
import { useLoadState } from './helpers'

const MONTHS = ['Oca', 'Şub', 'Mar', 'Nis', 'May', 'Haz', 'Tem', 'Ağu', 'Eyl', 'Eki', 'Kas', 'Ara']
const monthLabel = (key) => {
  const [y, m] = key.split('-')
  return `${MONTHS[Number(m) - 1]} ${y}`
}

export default function OverviewTab() {
  const [data, setData] = useState(null)
  const ls = useLoadState()
  const { track } = ls
  const load = useCallback(() => track(getOverview()).then((r) => r && setData(r)), [track])

  useEffect(() => {
    load()
  }, [load])

  if (!data) return <LoadState state={ls} onRetry={load} />

  const { donations, pool, applications } = data
  return (
    <>
      <div className="mb-6 grid grid-cols-2 gap-3 md:grid-cols-4">
        <Stat label="Toplam bağış" value={formatTL(donations.amount_tl)} hint={`${donations.count} bağış · ${donations.meals} öğün`} />
        <Stat label="Kullanılabilir öğün" value={pool.available} hint={`${pool.allocated} öğün aktif kodda ayrılmış`} />
        <Stat label="Dağıtılan ücretsiz öğün" value={pool.distributed} />
        <Stat label="Başvurular" value={`${applications.pending} bekleyen`} hint={`${applications.approved_active} geçerli onay · ${applications.rejected} ret`} />
      </div>

      <Card title="Yemekhane bazlı dağıtım">
        <Table head={['Yemekhane', 'Askıda öğün', 'İndirimli yemek']}>
          {data.by_cafeteria.map((c) => (
            <tr key={c.cafeteria_id}>
              <Td>{c.name}</Td>
              <Td>{c.suspended_meals}</Td>
              <Td>{c.discounted_meals}</Td>
            </tr>
          ))}
        </Table>
      </Card>

      <Card title="Aylık dağıtım (son 6 ay, Türkiye saati)">
        <Table head={['Ay', 'Askıda öğün (dağıtılan)', 'İndirimli yemek (teslim)', 'Bağışlanan öğün']}>
          {data.monthly.map((m) => (
            <tr key={m.month}>
              <Td>{monthLabel(m.month)}</Td>
              <Td>{m.suspended_meals}</Td>
              <Td>{m.discounted_meals}</Td>
              <Td>{m.donated_meals}</Td>
            </tr>
          ))}
        </Table>
        <p className="mt-3 text-xs text-gray-500">
          Askıda öğün ve indirimli yemek teslimatları yalnızca bu raporda ayrı gösterilir; görevli
          ekranında ayırt edilmez. Grafikli istatistik paneli S5'te eklenecek.
        </p>
      </Card>
    </>
  )
}
