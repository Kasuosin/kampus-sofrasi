import { useCallback, useEffect, useState } from 'react'

import {
  assignStaff,
  createCafeteria,
  getCafeteriaStaff,
  listCafeterias,
  listUsers,
  setServiceWindows,
  unassignStaff,
  updateCafeteria,
} from '../../api/admin'
import { Alert } from '../../components/ui'
import { Btn, Card, Input, LoadState } from './common'
import { useAction, useLoadState } from './helpers'

const hhmm = (t) => t.slice(0, 5)

function ServiceWindowsEditor({ cafeteria, onSaved }) {
  const [rows, setRows] = useState(
    cafeteria.service_windows.map((w) => ({ label: w.label || '', start_time: hhmm(w.start_time), end_time: hhmm(w.end_time) })),
  )
  const { busy, message, run } = useAction()
  const set = (i, k, v) => setRows((r) => r.map((row, j) => (j === i ? { ...row, [k]: v } : row)))

  return (
    <div data-testid={`windows-${cafeteria.id}`}>
      <h4 className="mb-2 text-sm font-semibold text-gray-800">Servis saatleri (Türkiye saati, her gün)</h4>
      <p className="mb-2 text-xs text-gray-500">Askıda öğün kodu yalnızca bu aralıklarda oluşturulabilir.</p>
      {message && <Alert kind={message.kind}>{message.text}</Alert>}
      <div className="space-y-2">
        {rows.map((row, i) => (
          // eslint-disable-next-line react/no-array-index-key
          <div key={i} className="flex flex-wrap items-end gap-2">
            <Input label="Ad" id={`wl-${cafeteria.id}-${i}`} className="w-28" value={row.label} maxLength={40} onChange={(e) => set(i, 'label', e.target.value)} />
            <Input label="Başlangıç" id={`ws-${cafeteria.id}-${i}`} type="time" value={row.start_time} onChange={(e) => set(i, 'start_time', e.target.value)} />
            <Input label="Bitiş" id={`we-${cafeteria.id}-${i}`} type="time" value={row.end_time} onChange={(e) => set(i, 'end_time', e.target.value)} />
            <Btn variant="secondary" className="mb-0.5" onClick={() => setRows((r) => r.filter((_, j) => j !== i))}>Sil</Btn>
          </div>
        ))}
      </div>
      <div className="mt-3 flex gap-2">
        <Btn variant="secondary" disabled={rows.length >= 6} onClick={() => setRows((r) => [...r, { label: '', start_time: '', end_time: '' }])}>
          Aralık ekle
        </Btn>
        <Btn
          disabled={busy || rows.some((r) => !r.start_time || !r.end_time)}
          onClick={() =>
            run(() => setServiceWindows(cafeteria.id, rows.map((r) => ({ label: r.label || null, start_time: r.start_time, end_time: r.end_time }))), 'Servis saatleri kaydedildi.').then((r) => r && onSaved())
          }
        >
          Saatleri kaydet
        </Btn>
      </div>
    </div>
  )
}

function StaffAssignments({ cafeteria, allStaff }) {
  const [assigned, setAssigned] = useState([])
  const [pick, setPick] = useState('')
  const { busy, message, run } = useAction()
  const ls = useLoadState()
  const { track } = ls
  const load = useCallback(() => track(getCafeteriaStaff(cafeteria.id)).then((r) => r && setAssigned(r)), [cafeteria.id, track])
  useEffect(() => {
    load()
  }, [load])
  const free = allStaff.filter((s) => !assigned.some((a) => a.id === s.id))

  return (
    <div>
      <h4 className="mb-2 text-sm font-semibold text-gray-800">Atanmış görevliler</h4>
      <LoadState state={ls} onRetry={load} />
      {message && <Alert kind={message.kind}>{message.text}</Alert>}
      <ul className="mb-2 space-y-1 text-sm">
        {assigned.length === 0 && <li className="text-gray-500">Atanmış görevli yok.</li>}
        {assigned.map((s) => (
          <li key={s.id} className="flex items-center justify-between gap-2">
            <span>
              {s.full_name} <span className="text-gray-500">{s.email}</span>
            </span>
            <Btn variant="secondary" disabled={busy} onClick={() => run(() => unassignStaff(cafeteria.id, s.id), 'Atama kaldırıldı.').then(load)}>
              Kaldır
            </Btn>
          </li>
        ))}
      </ul>
      <div className="flex gap-2">
        <select aria-label="Görevli seç" value={pick} onChange={(e) => setPick(e.target.value)} className="min-w-0 flex-1 rounded-lg border border-gray-300 px-3 py-1.5 text-sm">
          <option value="">Görevli seçin…</option>
          {free.map((s) => (
            <option key={s.id} value={s.id}>{s.display_name} ({s.email})</option>
          ))}
        </select>
        <Btn disabled={!pick || busy} onClick={() => run(() => assignStaff(cafeteria.id, pick), 'Görevli atandı.').then(() => { setPick(''); load() })}>
          Ata
        </Btn>
      </div>
    </div>
  )
}

function CafeteriaRow({ cafeteria, allStaff, onChanged }) {
  const [open, setOpen] = useState(false)
  const [name, setName] = useState(cafeteria.name)
  const [location, setLocation] = useState(cafeteria.location || '')
  const { busy, message, run } = useAction()

  return (
    <li className="rounded-xl border border-gray-200 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="font-semibold text-gray-900">
            {cafeteria.name}{' '}
            {!cafeteria.is_active && <span className="rounded-full bg-gray-200 px-2 py-0.5 text-xs text-gray-700">Pasif</span>}
          </p>
          <p className="text-xs text-gray-500">
            {cafeteria.location || 'Konum yok'} · Servis:{' '}
            {cafeteria.service_windows.length ? cafeteria.service_windows.map((w) => `${hhmm(w.start_time)}–${hhmm(w.end_time)}`).join(', ') : 'tanımlı değil'}
          </p>
        </div>
        <div className="flex gap-2">
          <Btn
            variant="secondary"
            disabled={busy}
            onClick={() => run(() => updateCafeteria(cafeteria.id, { is_active: !cafeteria.is_active }), cafeteria.is_active ? 'Pasifleştirildi.' : 'Aktifleştirildi.').then((r) => r && onChanged())}
          >
            {cafeteria.is_active ? 'Pasifleştir' : 'Aktifleştir'}
          </Btn>
          <Btn variant="secondary" onClick={() => setOpen((o) => !o)}>{open ? 'Kapat' : 'Düzenle'}</Btn>
        </div>
      </div>
      {message && <div className="mt-2"><Alert kind={message.kind}>{message.text}</Alert></div>}
      {open && (
        <div className="mt-4 grid gap-6 border-t border-gray-100 pt-4 lg:grid-cols-3">
          <div className="space-y-2">
            <h4 className="text-sm font-semibold text-gray-800">Bilgiler</h4>
            <Input label="Ad" id={`cn-${cafeteria.id}`} value={name} onChange={(e) => setName(e.target.value)} />
            <Input label="Konum" id={`cl-${cafeteria.id}`} value={location} onChange={(e) => setLocation(e.target.value)} />
            <Btn disabled={busy || name.trim().length < 2} onClick={() => run(() => updateCafeteria(cafeteria.id, { name, location: location || null }), 'Kaydedildi.').then((r) => r && onChanged())}>
              Kaydet
            </Btn>
          </div>
          <ServiceWindowsEditor cafeteria={cafeteria} onSaved={onChanged} />
          <StaffAssignments cafeteria={cafeteria} allStaff={allStaff} />
        </div>
      )}
    </li>
  )
}

export default function CafeteriasTab() {
  const [items, setItems] = useState([])
  const [staff, setStaff] = useState([])
  const [form, setForm] = useState({ name: '', location: '' })
  const { busy, message, run } = useAction()

  const list = useLoadState()
  const { track: trackList } = list
  const load = useCallback(async () => {
    const res = await trackList(Promise.all([listCafeterias(), listUsers({ role: 'staff' })]))
    if (!res) return
    const [c, s] = res
    // Aktif yemekhaneler üstte; pasifler (geçmiş kayıtlar için saklananlar) altta
    setItems([...c].sort((x, y) => Number(y.is_active) - Number(x.is_active) || x.name.localeCompare(y.name, 'tr')))
    setStaff(s.filter((u) => u.status === 'ACTIVE'))
  }, [trackList])
  useEffect(() => {
    // oxlint-disable-next-line react/set-state-in-effect -- load() state'i await sonrasında günceller
    load()
  }, [load])

  return (
    <>
      <Card title="Yemekhane ekle">
        {message && <Alert kind={message.kind}>{message.text}</Alert>}
        <form
          className="flex flex-wrap items-end gap-3"
          onSubmit={async (e) => {
            e.preventDefault()
            const ok = await run(() => createCafeteria({ name: form.name, location: form.location || null }), 'Yemekhane eklendi.')
            if (ok) {
              setForm({ name: '', location: '' })
              load()
            }
          }}
        >
          <Input label="Ad" id="new-cafe-name" required minLength={2} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          <Input label="Konum" id="new-cafe-location" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} />
          <Btn type="submit" disabled={busy}>Ekle</Btn>
        </form>
      </Card>
      <Card title="Yemekhaneler">
        <p className="mb-3 text-xs text-gray-500">Yemekhaneler silinmez; geçmiş kayıtlar korunsun diye pasifleştirilir.</p>
        <LoadState state={list} onRetry={load} />
        <ul className="space-y-3">
          {items.map((c) => (
            <CafeteriaRow key={c.id} cafeteria={c} allStaff={staff} onChanged={load} />
          ))}
        </ul>
      </Card>
    </>
  )
}
