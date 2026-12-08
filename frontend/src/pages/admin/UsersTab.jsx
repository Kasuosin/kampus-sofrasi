import { useCallback, useEffect, useState } from 'react'

import {
  activateUser,
  createStaff,
  excuseNoShow,
  getUserAudit,
  getUserNoShows,
  liftRestriction,
  listCafeterias,
  listUsers,
  suspendUser,
  updateStaff,
} from '../../api/admin'
import { Alert } from '../../components/ui'
import { formatDateTime } from '../../utils/format'
import { Btn, Card, Input, LoadState, Table, Td } from './common'
import { ACTION_LABELS, useAction, useLoadState } from './helpers'

const STATUS = { ACTIVE: 'Aktif', SUSPENDED: 'Askıda', DISABLED: 'Devre dışı' }

function History({ user, onClose }) {
  const [logs, setLogs] = useState(null)
  const ls = useLoadState()
  const { track } = ls
  const load = useCallback(() => track(getUserAudit(user.id)).then((r) => r && setLogs(r)), [user.id, track])
  useEffect(() => {
    load()
  }, [load])
  return (
    <div className="mt-4 rounded-xl border border-gray-200 bg-gray-50 p-4" data-testid="user-history">
      <div className="mb-2 flex items-center justify-between">
        <p className="font-semibold text-gray-900">İşlem geçmişi: {user.display_name}</p>
        <Btn variant="secondary" onClick={onClose}>Kapat</Btn>
      </div>
      <LoadState state={ls} onRetry={load} />
      {logs && (
        <Table head={['Zaman', 'İşlem', 'Yapan']} empty="Kayıt yok.">
          {logs.map((l) => (
            <tr key={l.id}>
              <Td className="whitespace-nowrap">{formatDateTime(l.created_at)}</Td>
              <Td>{ACTION_LABELS[l.action] || l.action}</Td>
              <Td>{l.actor_name || 'Sistem'}</Td>
            </tr>
          ))}
        </Table>
      )}
    </div>
  )
}

/** Teslim alınmayan rezervasyonlar ve kısıtlamalar; yönetici kaydı düzeltebilir veya kısıtlamayı kaldırabilir. */
function NoShowPanel({ user, onClose }) {
  const [data, setData] = useState(null)
  const [note, setNote] = useState({}) // { [id]: metin }
  const { busy, message, run } = useAction()
  const ls = useLoadState()
  const { track } = ls
  const load = useCallback(() => track(getUserNoShows(user.id)).then((r) => r && setData(r)), [user.id, track])
  useEffect(() => {
    load()
  }, [load])
  const noteFor = (id) => (note[id] || '').trim()
  const noteInput = (id, label) => (
    <input
      aria-label={label}
      placeholder="Gerekçe (zorunlu)"
      value={note[id] || ''}
      onChange={(e) => setNote({ ...note, [id]: e.target.value })}
      className="w-44 rounded-lg border border-gray-300 px-2 py-1 text-sm"
      maxLength={300}
    />
  )
  return (
    <div className="mt-4 rounded-xl border border-gray-200 bg-gray-50 p-4" data-testid="user-no-shows">
      <div className="mb-2 flex items-center justify-between gap-2">
        <p className="font-semibold text-gray-900">Teslim alınmayan rezervasyonlar: {user.display_name}</p>
        <Btn variant="secondary" onClick={onClose}>Kapat</Btn>
      </div>
      {message && <Alert kind={message.kind}>{message.text}</Alert>}
      <LoadState state={ls} onRetry={load} />
      {data && (
        <>
          <p className="mb-3 text-sm text-gray-700">
            Sayılan: <strong>{data.count}/{data.threshold}</strong> (son {data.window_days} gün; son kısıtlamadan sonrakiler). Mazeretli sayılan kayıt sayaçtan düşer; mevcut kısıtlama ayrıca kaldırılmalıdır.
          </p>
          <h3 className="mb-1 text-sm font-semibold text-gray-800">Kısıtlamalar</h3>
          <Table head={['Başlangıç', 'Bitiş', 'Durum', '']} empty="Kısıtlama yok.">
            {data.restrictions.map((r) => (
              <tr key={r.id}>
                <Td className="whitespace-nowrap">{formatDateTime(r.starts_at)}</Td>
                <Td className="whitespace-nowrap">{formatDateTime(r.ends_at)}</Td>
                <Td>{r.lifted_at ? `Kaldırıldı (${r.lift_note})` : r.active ? <span className="font-semibold text-red-700">Aktif</span> : 'Süresi doldu'}</Td>
                <Td>
                  {r.active && (
                    <div className="flex flex-wrap gap-2">
                      {noteInput(r.id, 'Kaldırma gerekçesi')}
                      <Btn disabled={busy || noteFor(r.id).length < 3} onClick={() => run(() => liftRestriction(r.id, noteFor(r.id)), 'Kısıtlama kaldırıldı.').then((d) => d && setData(d))}>
                        Kaldır
                      </Btn>
                    </div>
                  )}
                </Td>
              </tr>
            ))}
          </Table>
          <h3 className="mb-1 mt-4 text-sm font-semibold text-gray-800">Son 90 gün</h3>
          <Table head={['Süre doldu', 'Yemek', 'Yemekhane', 'Durum', '']} empty="Teslim alınmayan rezervasyon yok.">
            {data.no_shows.map((r) => (
              <tr key={r.reservation_id}>
                <Td className="whitespace-nowrap">{formatDateTime(r.expires_at)}</Td>
                <Td>{r.listing_name}</Td>
                <Td>{r.cafeteria_name}</Td>
                <Td>{r.excused ? `Mazeretli (${r.excuse_note})` : 'No-show'}</Td>
                <Td>
                  {!r.excused && (
                    <div className="flex flex-wrap gap-2">
                      {noteInput(r.reservation_id, 'Düzeltme gerekçesi')}
                      <Btn variant="secondary" disabled={busy || noteFor(r.reservation_id).length < 3} onClick={() => run(() => excuseNoShow(r.reservation_id, noteFor(r.reservation_id)), 'Kayıt mazeretli sayıldı.').then((d) => d && setData(d))}>
                        Mazeretli say
                      </Btn>
                    </div>
                  )}
                </Td>
              </tr>
            ))}
          </Table>
        </>
      )}
    </div>
  )
}

function SuspendControls({ user, onChanged }) {
  const [reason, setReason] = useState('')
  const [asking, setAsking] = useState(false)
  const { busy, message, run } = useAction()
  if (user.role === 'admin') return null
  return (
    <div className="flex flex-wrap items-center gap-2">
      {message && <span className={`text-xs ${message.kind === 'error' ? 'text-red-700' : 'text-brand-700'}`}>{message.text}</span>}
      {user.status === 'SUSPENDED' ? (
        <Btn variant="secondary" disabled={busy} onClick={() => run(() => activateUser(user.id), 'Aktifleştirildi.').then((r) => r && onChanged())}>
          Aktifleştir
        </Btn>
      ) : asking ? (
        <>
          <input aria-label="Askıya alma gerekçesi" placeholder="Gerekçe (zorunlu)" value={reason} onChange={(e) => setReason(e.target.value)} className="rounded-lg border border-gray-300 px-2 py-1 text-sm" maxLength={300} />
          <Btn variant="danger" disabled={busy || reason.trim().length < 3} onClick={() => run(() => suspendUser(user.id, reason.trim()), 'Askıya alındı.').then((r) => r && onChanged())}>
            Onayla
          </Btn>
          <Btn variant="secondary" onClick={() => setAsking(false)}>Vazgeç</Btn>
        </>
      ) : (
        <Btn variant="secondary" onClick={() => setAsking(true)}>Askıya al</Btn>
      )}
    </div>
  )
}

function StaffSection({ cafeterias, onHistory }) {
  const [staff, setStaff] = useState([])
  const [form, setForm] = useState({ full_name: '', email: '', cafeteria_ids: [] })
  const [editing, setEditing] = useState(null)
  const { busy, message, run } = useAction()
  const ls = useLoadState()
  const { track } = ls
  const load = useCallback(() => track(listUsers({ role: 'staff' })).then((r) => r && setStaff(r)), [track])
  useEffect(() => {
    load()
  }, [load])
  const cafeName = (id) => cafeterias.find((c) => c.id === id)?.name || '?'

  return (
    <Card title="Görevliler">
      {message && <Alert kind={message.kind}>{message.text}</Alert>}
      <form
        className="mb-5 grid gap-3 md:grid-cols-3"
        onSubmit={async (e) => {
          e.preventDefault()
          const ok = await run(() => createStaff(form), 'Görevli oluşturuldu. Görevli, giriş sayfasındaki "Parolamı unuttum" ile kendi parolasını belirlemelidir.')
          if (ok) {
            setForm({ full_name: '', email: '', cafeteria_ids: [] })
            load()
          }
        }}
      >
        <Input label="Ad soyad" id="staff-name" required minLength={2} value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
        <Input label="E-posta" id="staff-email" type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
        <fieldset className="text-sm">
          <legend className="mb-1 font-medium text-gray-800">Yemekhaneler</legend>
          {cafeterias.filter((c) => c.is_active).map((c) => (
            <label key={c.id} className="mr-3 inline-flex items-center gap-1">
              <input
                type="checkbox"
                checked={form.cafeteria_ids.includes(c.id)}
                onChange={(e) =>
                  setForm({ ...form, cafeteria_ids: e.target.checked ? [...form.cafeteria_ids, c.id] : form.cafeteria_ids.filter((x) => x !== c.id) })
                }
              />
              {c.name}
            </label>
          ))}
        </fieldset>
        <div className="md:col-span-3">
          <Btn type="submit" disabled={busy}>Görevli oluştur</Btn>
          <span className="ml-3 text-xs text-gray-500">Parola belirlenmez; görevli e-postasına gelen kodla kendisi belirler.</span>
        </div>
      </form>
      <LoadState state={ls} onRetry={load} />
      <Table head={['Ad', 'E-posta', 'Yemekhaneler', 'Durum', '']}>
        {staff.map((u) =>
          editing?.id === u.id ? (
            <tr key={u.id}>
              <Td><input aria-label="Ad" value={editing.full_name} onChange={(e) => setEditing({ ...editing, full_name: e.target.value })} className="w-full rounded border border-gray-300 px-2 py-1" /></Td>
              <Td><input aria-label="E-posta" value={editing.email} onChange={(e) => setEditing({ ...editing, email: e.target.value })} className="w-full rounded border border-gray-300 px-2 py-1" /></Td>
              <Td>{u.cafeteria_ids.map(cafeName).join(', ') || '—'}</Td>
              <Td>{STATUS[u.status]}</Td>
              <Td>
                <div className="flex gap-2">
                  <Btn disabled={busy} onClick={() => run(() => updateStaff(u.id, { full_name: editing.full_name, email: editing.email }), 'Güncellendi.').then((r) => { if (r) { setEditing(null); load() } })}>Kaydet</Btn>
                  <Btn variant="secondary" onClick={() => setEditing(null)}>Vazgeç</Btn>
                </div>
              </Td>
            </tr>
          ) : (
            <tr key={u.id}>
              <Td>{u.display_name}</Td>
              <Td>{u.email}</Td>
              <Td>{u.cafeteria_ids.map(cafeName).join(', ') || <span className="text-gray-400">Atanmamış</span>}</Td>
              <Td>{STATUS[u.status]}</Td>
              <Td>
                <div className="flex flex-wrap gap-2">
                  <Btn variant="secondary" onClick={() => setEditing({ id: u.id, full_name: u.display_name, email: u.email })}>Düzenle</Btn>
                  <Btn variant="secondary" onClick={() => onHistory(u)}>Geçmiş</Btn>
                  <SuspendControls user={u} onChanged={load} />
                </div>
              </Td>
            </tr>
          ),
        )}
      </Table>
      <p className="mt-2 text-xs text-gray-500">Yemekhane atamaları "Yemekhaneler" sekmesinden de değiştirilebilir.</p>
    </Card>
  )
}

function StudentSection({ onHistory, onNoShows }) {
  const [q, setQ] = useState('')
  const [rows, setRows] = useState(null)
  const [searched, setSearched] = useState(false)
  const ls = useLoadState()
  const { track } = ls
  const search = useCallback(
    (term) => {
      setSearched(true)
      return track(listUsers({ role: 'student', q: term || undefined })).then((r) => r && setRows(r))
    },
    [track],
  )

  return (
    <Card title="Öğrenci hesapları">
      <form
        className="mb-3 flex gap-2"
        onSubmit={(e) => {
          e.preventDefault()
          search(q.trim())
        }}
      >
        <input aria-label="Öğrenci ara" placeholder="Öğrenci no veya ad" value={q} onChange={(e) => setQ(e.target.value)} className="min-w-0 flex-1 rounded-lg border border-gray-300 px-3 py-2" />
        <Btn type="submit">Ara</Btn>
      </form>
      {searched && <LoadState state={ls} onRetry={() => search(q.trim())} />}
      {rows && (
        <Table head={['Öğrenci no', 'Ad', 'Durum', 'Son giriş', '']} empty="Eşleşen öğrenci hesabı yok.">
          {rows.map((u) => (
            <tr key={u.id}>
              <Td className="font-mono">{u.student_no}</Td>
              <Td>{u.display_name}</Td>
              <Td>{STATUS[u.status]}</Td>
              <Td>{u.last_login_at ? formatDateTime(u.last_login_at) : '—'}</Td>
              <Td>
                <div className="flex flex-wrap gap-2">
                  <Btn variant="secondary" onClick={() => onHistory(u)}>Geçmiş</Btn>
                  <Btn variant="secondary" onClick={() => onNoShows(u)}>No-show</Btn>
                  <SuspendControls user={u} onChanged={() => search(q.trim())} />
                </div>
              </Td>
            </tr>
          ))}
        </Table>
      )}
      {rows?.length >= 100 && <p className="mt-2 text-xs text-amber-700">İlk 100 sonuç gösteriliyor; aradığınız kişi yoksa aramayı daraltın.</p>}
      <p className="mt-2 text-xs text-gray-500">Askıya alınan kullanıcının tüm oturumları anında sonlanır.</p>
    </Card>
  )
}

export default function UsersTab() {
  const [cafeterias, setCafeterias] = useState([])
  const [history, setHistory] = useState(null)
  const [noShows, setNoShows] = useState(null)
  useEffect(() => {
    // Yemekhane adları yalnızca görevli listesinde gösterim içindir; hata olursa liste yine açılır
    listCafeterias().then(setCafeterias).catch(() => {})
  }, [])
  return (
    <>
      <StaffSection cafeterias={cafeterias} onHistory={setHistory} />
      <StudentSection onHistory={(u) => { setNoShows(null); setHistory(u) }} onNoShows={(u) => { setHistory(null); setNoShows(u) }} />
      {noShows && <NoShowPanel key={noShows.id} user={noShows} onClose={() => setNoShows(null)} />}
      {history && <History key={history.id} user={history} onClose={() => setHistory(null)} />}
    </>
  )
}
