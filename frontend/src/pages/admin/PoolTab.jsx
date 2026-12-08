import { useCallback, useEffect, useState } from 'react'

import { createDonation, createSponsor, getPool, listDonations, listSponsors, PAGE_SIZE } from '../../api/admin'
import { Alert } from '../../components/ui'
import { formatTL } from '../../utils/format'
import { Btn, Card, Input, LoadState, Pager, Stat, Table, Td } from './common'
import { formatDate, useAction, useLoadState } from './helpers'

const EMPTY_DONATION = { sponsor_id: '', meal_count: '', amount_tl: '', donated_on: '', note: '' }

export default function PoolTab() {
  const [pool, setPool] = useState(null)
  const [sponsors, setSponsors] = useState([])
  const [donations, setDonations] = useState([])
  const [donationOffset, setDonationOffset] = useState(0)
  const [sponsor, setSponsor] = useState({ name: '', type: 'CORPORATE', is_anonymous: false, contact_note: '' })
  const [donation, setDonation] = useState(EMPTY_DONATION)
  const sponsorAction = useAction()
  const donationAction = useAction()

  const ls = useLoadState()
  const { track } = ls
  const load = useCallback(async () => {
    const res = await track(Promise.all([getPool(), listSponsors(), listDonations(donationOffset)]))
    if (!res) return
    const [p, s, d] = res
    setPool(p)
    setSponsors(s)
    setDonations(d)
  }, [donationOffset, track])

  useEffect(() => {
    // oxlint-disable-next-line react/set-state-in-effect -- load() state'i await sonrasında günceller
    load()
  }, [load])

  async function addSponsor(e) {
    e.preventDefault()
    const ok = await sponsorAction.run(() => createSponsor({ ...sponsor, contact_note: sponsor.contact_note || null }), 'Sponsor eklendi.')
    if (ok) {
      setSponsor({ name: '', type: 'CORPORATE', is_anonymous: false, contact_note: '' })
      load()
    }
  }

  async function addDonation(e) {
    e.preventDefault()
    const body = {
      sponsor_id: donation.sponsor_id || null,
      meal_count: Number(donation.meal_count),
      amount_tl: donation.amount_tl ? String(donation.amount_tl).replace(',', '.') : null,
      donated_on: donation.donated_on || null,
      note: donation.note || null,
    }
    const ok = await donationAction.run(() => createDonation(body), `${body.meal_count} öğün havuza eklendi.`)
    if (ok) {
      setDonation(EMPTY_DONATION)
      load()
    }
  }

  const setD = (k) => (e) => setDonation((d) => ({ ...d, [k]: e.target.value }))

  return (
    <>
      <LoadState state={ls} onRetry={load} />
      {pool && (
        <div className="mb-6 grid grid-cols-3 gap-3" data-testid="pool-stats">
          <Stat label="Kullanılabilir" value={pool.available} />
          <Stat label="Aktif kodda ayrılmış" value={pool.allocated} hint="Süre dolarsa havuza döner" />
          <Stat label="Dağıtılan" value={pool.distributed} />
        </div>
      )}

      <Card title="Bağış ekle">
        {donationAction.message && <Alert kind={donationAction.message.kind}>{donationAction.message.text}</Alert>}
        <form onSubmit={addDonation} className="grid gap-3 md:grid-cols-3">
          <label className="block text-sm">
            <span className="mb-1 block font-medium text-gray-800">Sponsor</span>
            <select value={donation.sponsor_id} onChange={setD('sponsor_id')} className="w-full rounded-lg border border-gray-300 px-3 py-2">
              <option value="">Anonim / kayıtsız bağışçı</option>
              {sponsors.map((s) => (
                <option key={s.id} value={s.id}>{s.name}</option>
              ))}
            </select>
          </label>
          <Input label="Öğün sayısı" id="meal_count" type="number" min="1" max="10000" required value={donation.meal_count} onChange={setD('meal_count')} />
          <Input label="Bağış tutarı (TL, isteğe bağlı)" id="amount_tl" inputMode="decimal" value={donation.amount_tl} onChange={setD('amount_tl')} />
          <Input label="Bağış tarihi" id="donated_on" type="date" value={donation.donated_on} onChange={setD('donated_on')} />
          <Input label="Not (isteğe bağlı)" id="donation_note" className="md:col-span-2" maxLength={300} value={donation.note} onChange={setD('note')} />
          <div className="md:col-span-3">
            <Btn type="submit" disabled={donationAction.busy || !Number(donation.meal_count)}>Bağışı kaydet ve havuza ekle</Btn>
          </div>
        </form>
      </Card>

      <Card title="Bağışlar">
        <Table head={['Tarih', 'Sponsor', 'Öğün', 'Tutar', 'Not']} empty="Henüz bağış yok.">
          {donations.map((d) => (
            <tr key={d.id}>
              <Td>{formatDate(d.donated_on)}</Td>
              <Td>{d.sponsor_name || 'Anonim'}</Td>
              <Td>{d.meal_count}</Td>
              <Td>{d.amount_tl ? formatTL(d.amount_tl) : '—'}</Td>
              <Td className="text-gray-600">{d.note || ''}</Td>
            </tr>
          ))}
        </Table>
        <Pager offset={donationOffset} pageSize={PAGE_SIZE} count={donations.length} onChange={setDonationOffset} />
      </Card>

      <Card title="Sponsorlar">
        {sponsorAction.message && <Alert kind={sponsorAction.message.kind}>{sponsorAction.message.text}</Alert>}
        <form onSubmit={addSponsor} className="mb-4 grid gap-3 md:grid-cols-4">
          <Input label="Ad" id="sponsor_name" required minLength={2} value={sponsor.name} onChange={(e) => setSponsor({ ...sponsor, name: e.target.value })} />
          <label className="block text-sm">
            <span className="mb-1 block font-medium text-gray-800">Tür</span>
            <select value={sponsor.type} onChange={(e) => setSponsor({ ...sponsor, type: e.target.value })} className="w-full rounded-lg border border-gray-300 px-3 py-2">
              <option value="CORPORATE">Kurumsal</option>
              <option value="INDIVIDUAL">Bireysel</option>
            </select>
          </label>
          <Input label="Kısa not (isteğe bağlı)" id="contact_note" maxLength={300} value={sponsor.contact_note} onChange={(e) => setSponsor({ ...sponsor, contact_note: e.target.value })} />
          <label className="flex items-end gap-2 pb-2 text-sm">
            <input type="checkbox" checked={sponsor.is_anonymous} onChange={(e) => setSponsor({ ...sponsor, is_anonymous: e.target.checked })} />
            Raporlarda adı gizlensin
          </label>
          <div className="md:col-span-4">
            <Btn type="submit" disabled={sponsorAction.busy}>Sponsor ekle</Btn>
          </div>
        </form>
        <p className="mb-3 text-xs text-gray-500">Sponsorlar sisteme giriş yapmaz. Yalnızca gerekli en az bilgi tutulur.</p>
        <Table head={['Ad', 'Tür', 'Anonim', 'Not']} empty="Henüz sponsor yok.">
          {sponsors.map((s) => (
            <tr key={s.id}>
              <Td>{s.name}</Td>
              <Td>{s.type === 'CORPORATE' ? 'Kurumsal' : 'Bireysel'}</Td>
              <Td>{s.is_anonymous ? 'Evet' : 'Hayır'}</Td>
              <Td className="text-gray-600">{s.contact_note || ''}</Td>
            </tr>
          ))}
        </Table>
      </Card>
    </>
  )
}
