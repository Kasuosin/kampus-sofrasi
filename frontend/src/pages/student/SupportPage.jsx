import { useCallback, useEffect, useRef, useState } from 'react'

import {
  applyForSupport,
  cancelClaim,
  createClaim,
  getClaimQr,
  getSupportCafeterias,
  getSupportMe,
} from '../../api/support'
import AppShell from '../../components/AppShell'
import ReservationQr from '../../components/ReservationQr'
import Spinner from '../../components/Spinner'
import { Alert } from '../../components/ui'
import useCountdown from '../../hooks/useCountdown'
import { errorMessage } from '../../utils/errors'
import { formatCountdown, formatDateTime, formatTime } from '../../utils/format'

const STATUS = {
  PENDING: ['Değerlendiriliyor', 'bg-amber-100 text-amber-800'],
  APPROVED: ['Onaylandı', 'bg-brand-100 text-brand-700'],
  REJECTED: ['Reddedildi', 'bg-red-100 text-red-800'],
  EXPIRED: ['Süresi doldu', 'bg-gray-200 text-gray-700'],
}
const formatDate = (d) => new Date(`${d}T12:00:00`).toLocaleDateString('tr-TR')
const hhmm = (t) => t.slice(0, 5)

/**
 * Aktif öğün kodu kartı. Bilinçli olarak "askıda" / "ücretsiz" sözcüklerini İÇERMEZ: öğrenci QR'ı
 * gösterirken görevli ekrana baktığında destek türünü anlamamalıdır (dok. §9.4).
 */
function ActiveClaim({ claim, serverTime, fetchedAt, onCancel, onExpired, busy }) {
  const remaining = useCountdown(claim.expires_at, serverTime, fetchedAt)
  const [confirming, setConfirming] = useState(false)
  useEffect(() => {
    if (remaining === 0) onExpired()
  }, [remaining, onExpired])

  return (
    <section className="mb-6 rounded-2xl border-2 border-brand-500 bg-white p-5 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-brand-600">Teslim kodunuz</p>
          <h2 className="mt-1 text-xl font-bold text-gray-900">1 porsiyon · {claim.cafeteria_name}</h2>
          <p className="text-sm text-gray-600">Son geçerlilik: {formatTime(claim.expires_at)}</p>
        </div>
        <div className="w-full rounded-xl bg-gray-50 p-3 text-center sm:w-auto sm:bg-transparent sm:p-0 sm:text-right">
          <p className="text-xs text-gray-500">Kalan süre</p>
          <p
            aria-live="polite"
            className={`font-mono text-3xl font-bold ${remaining < 3 * 60000 ? 'text-red-600' : 'text-gray-900'}`}
          >
            {formatCountdown(remaining)}
          </p>
        </div>
      </div>
      <div className="mt-4 border-t border-gray-100 pt-4">
        <ReservationQr reservationId={claim.id} expired={remaining === 0} loadQr={getClaimQr} />
        <p className="mt-3 text-center text-xs text-gray-600">
          QR'ı {claim.cafeteria_name} görevlisine gösterin. Kod tek kullanımlıktır.
        </p>
      </div>
      <div className="mt-4 flex flex-wrap items-center gap-2">
        {confirming ? (
          <>
            <button
              type="button"
              disabled={busy}
              onClick={onCancel}
              className="whitespace-nowrap rounded-lg bg-red-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-60"
            >
              Evet, vazgeç
            </button>
            <button type="button" onClick={() => setConfirming(false)} className="rounded-lg border border-gray-300 px-4 py-2 text-sm">
              Geri
            </button>
          </>
        ) : (
          <button
            type="button"
            onClick={() => setConfirming(true)}
            className="rounded-lg border border-gray-300 px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50"
          >
            Kodu iptal et
          </button>
        )}
      </div>
    </section>
  )
}

function ApplyForm({ onDone }) {
  const [statement, setStatement] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      await applyForSupport(statement.trim())
      onDone('Başvurunuz alındı. Sonucu bu sayfadan takip edebilirsiniz.')
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} className="rounded-2xl border border-gray-200 bg-white p-5 shadow-sm">
      <h2 className="text-lg font-semibold text-gray-900">Askıda Öğün başvurusu</h2>
      <p className="mt-1 text-sm text-gray-600">
        Ekonomik nedenlerle yemeğe erişmekte zorlanıyorsanız başvurabilirsiniz. Onaylanırsa
        yemekhanelerin servis saatlerinde günde bir öğün ücretsiz alabilirsiniz.
      </p>
      <Alert>{error}</Alert>
      <label htmlFor="statement" className="mb-1 mt-4 block text-sm font-medium text-gray-800">
        Kısa açıklama (isteğe bağlı)
      </label>
      <textarea
        id="statement"
        rows={3}
        maxLength={1000}
        value={statement}
        onChange={(e) => setStatement(e.target.value)}
        className="w-full rounded-lg border border-gray-300 px-3 py-2"
      />
      <p className="mt-1 text-xs text-gray-500">
        Belge, gelir veya sağlık bilgisi yazmanız gerekmez. Açıklamanızı yalnızca yetkili yöneticiler
        görebilir.
      </p>
      <button
        type="submit"
        disabled={busy}
        className="mt-4 w-full rounded-lg bg-brand-600 px-4 py-2.5 font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
      >
        {busy ? 'Gönderiliyor…' : 'Başvur'}
      </button>
    </form>
  )
}

export default function SupportPage() {
  const [me, setMe] = useState(null)
  const [cafeterias, setCafeterias] = useState([])
  const [fetchedAt, setFetchedAt] = useState(0)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState(null)
  const [busy, setBusy] = useState(false)
  const lastActive = useRef(null)

  const load = useCallback(async () => {
    try {
      const [m, c] = await Promise.all([getSupportMe(), getSupportCafeterias()])
      const prev = lastActive.current
      if (prev && !m.active_claim && m.last_claim?.id === prev) {
        if (m.last_claim.status === 'USED') {
          setNotice({ kind: 'success', text: 'Teslimat tamamlandı. Afiyet olsun!' })
        } else if (m.last_claim.status === 'EXPIRED') {
          setNotice({
            kind: 'info',
            text: 'Öğün kodunuzun süresi doldu ve geçersiz hale geldi; öğün havuza geri döndü. Servis saatleri içinde yeni bir kod oluşturabilirsiniz.',
          })
        }
      }
      lastActive.current = m.active_claim?.id ?? null
      setMe(m)
      setCafeterias(c)
      setFetchedAt(Date.now())
    } catch (err) {
      setError(errorMessage(err))
    }
  }, [])

  useEffect(() => {
    // oxlint-disable-next-line react/set-state-in-effect -- load() state'i yalnızca await sonrasında günceller
    load()
  }, [load])

  const hasActive = Boolean(me?.active_claim)
  useEffect(() => {
    const id = setInterval(load, hasActive ? 5000 : 30000)
    return () => clearInterval(id)
  }, [load, hasActive])

  async function run(fn, message) {
    setBusy(true)
    setError('')
    setNotice(null)
    try {
      await fn()
      await load()
      if (message) setNotice({ kind: 'success', text: message })
    } catch (err) {
      setError(errorMessage(err))
      load()
    } finally {
      setBusy(false)
    }
  }

  if (!me) {
    return <AppShell title="Destek">{error ? <Alert>{error}</Alert> : <Spinner />}</AppShell>
  }

  const latest = me.applications[0]
  const canApply = !latest || ['REJECTED', 'EXPIRED'].includes(latest.status)
  const eligible = Boolean(me.eligible_until)
  const limitReached = me.today_used >= me.daily_limit

  return (
    <AppShell title={hasActive ? 'Öğün teslim kodu' : 'Askıda Öğün'}>
      <Alert>{error}</Alert>
      {notice && <Alert kind={notice.kind}>{notice.text}</Alert>}

      {hasActive && (
        <ActiveClaim
          claim={me.active_claim}
          serverTime={me.server_time}
          fetchedAt={fetchedAt}
          busy={busy}
          onExpired={load}
          onCancel={() => {
            lastActive.current = null
            run(() => cancelClaim(me.active_claim.id), 'Kod iptal edildi; öğün diğer öğrenciler için havuza döndü.')
          }}
        />
      )}

      {!hasActive && eligible && (
        <section className="mb-6 rounded-2xl border border-gray-200 bg-white p-5 shadow-sm">
          <h2 className="text-lg font-semibold text-gray-900">Öğün kodu oluştur</h2>
          <p className="mt-1 text-sm text-gray-600">
            Hakkınız <strong>{formatDate(me.eligible_until)}</strong> tarihine kadar geçerli. Bugün{' '}
            {me.today_used}/{me.daily_limit} öğün kullandınız. Kod, yemekhanenin servis saatleri
            içinde oluşturulabilir ve 15 dakika geçerlidir.
          </p>
          {!me.pool_has_meals && (
            <Alert kind="info">Şu an havuzda öğün yok. Yeni bağışlar geldiğinde tekrar deneyin.</Alert>
          )}
          <ul className="mt-4 space-y-3">
            {cafeterias.map((c) => (
              <li key={c.id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-gray-200 p-3">
                <div>
                  <p className="font-medium text-gray-900">{c.name}</p>
                  <p className="text-xs text-gray-500">
                    Servis:{' '}
                    {c.service_windows.length
                      ? c.service_windows.map((w) => `${hhmm(w.start_time)}–${hhmm(w.end_time)}`).join(', ')
                      : 'tanımlı değil'}{' '}
                    ·{' '}
                    <span className={c.open_now ? 'font-semibold text-brand-700' : 'text-gray-500'}>
                      {c.open_now ? 'Şu an açık' : 'Şu an kapalı'}
                    </span>
                  </p>
                </div>
                <button
                  type="button"
                  disabled={busy || !c.open_now || limitReached || !me.pool_has_meals}
                  onClick={() => run(() => createClaim(c.id))}
                  className="whitespace-nowrap rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:cursor-not-allowed disabled:bg-gray-300 disabled:text-gray-600"
                >
                  {limitReached ? 'Bugünkü hak kullanıldı' : 'Kod oluştur'}
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}

      {!hasActive && latest?.status === 'PENDING' && (
        <Alert kind="info">
          Başvurunuz {formatDateTime(latest.submitted_at)} tarihinde alındı ve değerlendiriliyor.
        </Alert>
      )}

      {!hasActive && canApply && <ApplyForm onDone={(m) => run(async () => {}, m)} />}

      {me.applications.length > 0 && !hasActive && (
        <section className="mt-8">
          <h2 className="mb-2 text-lg font-semibold text-gray-900">Başvuru geçmişim</h2>
          <ul className="divide-y divide-gray-200 rounded-xl border border-gray-200 bg-white">
            {me.applications.map((a) => (
              <li key={a.id} className="flex flex-wrap items-start justify-between gap-2 p-3 text-sm">
                <div>
                  <p className="text-gray-900">Başvuru: {formatDateTime(a.submitted_at)}</p>
                  {a.valid_until && (
                    <p className="text-xs text-gray-500">Geçerlilik: {formatDate(a.valid_until)}'e kadar</p>
                  )}
                  {a.decision_note && <p className="text-xs text-gray-600">Not: {a.decision_note}</p>}
                </div>
                <span className={`whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-semibold ${STATUS[a.status][1]}`}>
                  {STATUS[a.status][0]}
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </AppShell>
  )
}
