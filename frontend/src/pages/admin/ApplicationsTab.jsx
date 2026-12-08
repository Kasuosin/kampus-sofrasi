import { useCallback, useEffect, useState } from 'react'

import { approveApplication, getApplication, getSettings, listApplications, PAGE_SIZE, rejectApplication } from '../../api/admin'
import { Alert } from '../../components/ui'
import { errorMessage } from '../../utils/errors'
import { formatDateTime } from '../../utils/format'
import { Btn, Card, Pager, Table, Td } from './common'
import { formatDate, useAction } from './helpers'

const STATUS = {
  PENDING: 'Bekliyor',
  APPROVED: 'Onaylandı',
  REJECTED: 'Reddedildi',
  EXPIRED: 'Süresi doldu',
}

function Review({ id, termEnd, onDone, onClose }) {
  const [detail, setDetail] = useState(null)
  const [until, setUntil] = useState(termEnd)
  const [note, setNote] = useState('')
  const { busy, message, run } = useAction()

  useEffect(() => {
    getApplication(id).then(setDetail).catch(() => setDetail(false))
  }, [id])

  if (detail === null) return <p className="text-sm text-gray-500">Yükleniyor…</p>
  if (detail === false) return <Alert>Başvuru yüklenemedi.</Alert>

  const pending = detail.status === 'PENDING'
  return (
    <div className="mt-4 rounded-xl border border-amber-300 bg-amber-50 p-4" data-testid="application-review">
      <div className="flex items-start justify-between gap-2">
        <div>
          <p className="font-semibold text-gray-900">
            {detail.student_name} <span className="font-normal text-gray-500">({detail.student_no})</span>
          </p>
          <p className="text-xs text-gray-600">Başvuru: {formatDateTime(detail.submitted_at)} · {STATUS[detail.status]}</p>
        </div>
        <Btn variant="secondary" onClick={onClose}>Kapat</Btn>
      </div>
      <p className="mt-3 text-xs font-semibold uppercase tracking-wide text-amber-900">
        Gerekçe (hassas bilgi — görüntüleme kayda geçer)
      </p>
      <p className="mt-1 whitespace-pre-wrap rounded-lg bg-white p-3 text-sm text-gray-800">
        {detail.statement || (<span className="text-gray-400">{detail.anonymized_at ? `Gerekçe ve karar notu, saklama süresi dolduğu için ${formatDateTime(detail.anonymized_at)} tarihinde silindi (KVKK).` : 'Gerekçe yazılmamış.'}</span>)}
      </p>
      {message && <div className="mt-3"><Alert kind={message.kind}>{message.text}</Alert></div>}
      {pending && (
        <div className="mt-4 grid gap-3 md:grid-cols-2">
          <label className="block text-sm">
            <span className="mb-1 block font-medium text-gray-800">Geçerlilik bitişi</span>
            <input type="date" value={until} onChange={(e) => setUntil(e.target.value)} className="w-full rounded-lg border border-gray-300 px-3 py-2" />
            <span className="mt-1 block text-xs text-gray-500">Varsayılan: akademik dönem sonu ({formatDate(termEnd)})</span>
          </label>
          <label className="block text-sm">
            <span className="mb-1 block font-medium text-gray-800">Not (öğrenciye gösterilir)</span>
            <input value={note} maxLength={500} onChange={(e) => setNote(e.target.value)} className="w-full rounded-lg border border-gray-300 px-3 py-2" />
            <span className="mt-1 block text-xs text-gray-500">Hassas bilgi yazmayın.</span>
          </label>
          <div className="flex gap-2 md:col-span-2">
            <Btn disabled={busy} onClick={() => run(() => approveApplication(id, { valid_until: until || null, note: note || null }), 'Onaylandı.').then((r) => r && onDone())}>
              Onayla
            </Btn>
            <Btn variant="danger" disabled={busy} onClick={() => run(() => rejectApplication(id, { note: note || null }), 'Reddedildi.').then((r) => r && onDone())}>
              Reddet
            </Btn>
          </div>
        </div>
      )}
      {!pending && detail.decision_note && <p className="mt-3 text-sm text-gray-700">Karar notu: {detail.decision_note}</p>}
    </div>
  )
}

export default function ApplicationsTab() {
  const [status, setStatus] = useState('PENDING')
  const [rows, setRows] = useState([])
  const [offset, setOffset] = useState(0)
  const [termEnd, setTermEnd] = useState('')
  const [open, setOpen] = useState(null)
  const [error, setError] = useState('')

  const load = useCallback(() => {
    listApplications(status, offset).then(setRows).catch((e) => setError(errorMessage(e)))
  }, [status, offset])

  useEffect(() => {
    load()
  }, [load])
  useEffect(() => {
    // Varsayılan bitiş tarihi bilgisidir; alınamazsa onay ekranı tarih alanını boş gösterir
    getSettings()
      .then((s) => setTermEnd(s.find((x) => x.key === 'academic_term_end')?.value || ''))
      .catch(() => {})
  }, [])

  return (
    <Card
      title="Askıda Öğün başvuruları"
      actions={
        <select aria-label="Durum filtresi" value={status} onChange={(e) => {
            setOffset(0)
            setStatus(e.target.value)
          }} className="rounded-lg border border-gray-300 px-3 py-1.5 text-sm">
          <option value="PENDING">Bekleyen</option>
          <option value="APPROVED">Onaylanan</option>
          <option value="REJECTED">Reddedilen</option>
          <option value="EXPIRED">Süresi dolan</option>
          <option value="">Tümü</option>
        </select>
      }
    >
      <Alert>{error}</Alert>
      <p className="mb-3 text-xs text-gray-500">
        Listede gerekçe metni gösterilmez. Gerekçeyi görmek için "İncele"ye basın; her görüntüleme
        işlem geçmişine kaydedilir.
      </p>
      <Table head={['Öğrenci', 'No', 'Başvuru', 'Gerekçe', 'Durum', 'Geçerlilik', '']} empty="Bu durumda başvuru yok.">
        {rows.map((r) => (
          <tr key={r.id}>
            <Td>{r.student_name}</Td>
            <Td className="font-mono">{r.student_no}</Td>
            <Td>{formatDateTime(r.submitted_at)}</Td>
            <Td>{r.has_statement ? 'Var' : '—'}</Td>
            <Td>{STATUS[r.status]}</Td>
            <Td>{formatDate(r.valid_until)}</Td>
            <Td>
              <Btn variant="secondary" onClick={() => setOpen(r.id)}>İncele</Btn>
            </Td>
          </tr>
        ))}
      </Table>
      <Pager offset={offset} pageSize={PAGE_SIZE} count={rows.length} onChange={setOffset} />
      {open && (
        <Review
          key={open}
          id={open}
          termEnd={termEnd}
          onClose={() => setOpen(null)}
          onDone={() => {
            setOpen(null)
            load()
          }}
        />
      )}
    </Card>
  )
}
