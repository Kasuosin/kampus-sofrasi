import { useCallback, useEffect, useRef, useState } from 'react'

import { cancelReservation, createReservation, getListings, getMyReservations } from '../../api/meals'
import AppShell from '../../components/AppShell'
import Badge from '../../components/Badge'
import NoShowNotice from '../../components/NoShowNotice'
import ReservationQr from '../../components/ReservationQr'
import Spinner from '../../components/Spinner'
import { Alert } from '../../components/ui'
import useCountdown from '../../hooks/useCountdown'
import { errorMessage } from '../../utils/errors'
import {
  RESERVATION_STATUS,
  formatCountdown,
  formatDateTime,
  formatTL,
  formatTime,
} from '../../utils/format'

const POLL_MS = 30000 // ilan listesi 30 sn'de bir yenilenir (anlık arz)
const ACTIVE_POLL_MS = 5000 // aktif rezervasyon varken teslimat sonucu hızlı görünsün

function ActiveReservation({ reservation, serverTime, fetchedAt, onCancel, onExpired, busy }) {
  const remaining = useCountdown(reservation.expires_at, serverTime, fetchedAt)
  const [confirming, setConfirming] = useState(false)
  const { listing } = reservation

  useEffect(() => {
    if (remaining === 0) onExpired()
  }, [remaining, onExpired])

  return (
    <section
      aria-labelledby="active-title"
      className="mb-6 rounded-2xl border-2 border-brand-500 bg-white p-5 shadow-sm"
    >
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-brand-600">
            Aktif rezervasyonunuz
          </p>
          <h2 id="active-title" className="mt-1 text-xl font-bold text-gray-900">
            {listing.name}
          </h2>
          <p className="text-sm text-gray-600">
            {listing.cafeteria.name} · Teslim {formatTime(listing.pickup_start)}–
            {formatTime(listing.pickup_end)}
          </p>
          <p className="mt-2 text-sm text-gray-800">
            Öğrenci fiyatı: <strong>{formatTL(reservation.price_snapshot)}</strong>{' '}
            <span className="text-gray-500 line-through">
              {formatTL(reservation.normal_price_snapshot)}
            </span>
          </p>
        </div>
        <div className="w-full rounded-xl bg-gray-50 p-3 text-center sm:w-auto sm:bg-transparent sm:p-0 sm:text-right">
          <p className="text-xs text-gray-500">Kalan süre</p>
          <p
            className={`font-mono text-3xl font-bold ${remaining < 3 * 60000 ? 'text-red-600' : 'text-gray-900'}`}
            aria-live="polite"
          >
            {formatCountdown(remaining)}
          </p>
          <p className="text-xs text-gray-500">Son: {formatTime(reservation.expires_at)}</p>
        </div>
      </div>
      <div className="mt-4 border-t border-gray-100 pt-4">
        <div className="mb-3 flex items-center justify-center gap-2">
          <span className="text-sm text-gray-600">QR durumu:</span>
          {remaining > 0 ? (
            <span className="rounded-full bg-brand-100 px-2.5 py-0.5 text-xs font-semibold text-brand-700">
              Geçerli
            </span>
          ) : (
            <span className="rounded-full bg-gray-200 px-2.5 py-0.5 text-xs font-semibold text-gray-700">
              Süresi doldu
            </span>
          )}
        </div>
        <ReservationQr reservationId={reservation.id} expired={remaining === 0} />
        <p className="mt-3 text-center text-xs text-gray-600">
          QR'ı {listing.cafeteria.name} görevlisine gösterin. Kod tek kullanımlıktır ve yalnızca bu
          rezervasyon için, {formatTime(reservation.expires_at)}'e kadar geçerlidir.
        </p>
      </div>
      <p className="mt-3 rounded-lg bg-amber-50 p-2 text-xs text-amber-900">
        Süre dolmadan teslim alın; teslim alınmayan rezervasyon otomatik iptal edilir ve "teslim
        alınmadı" olarak kaydedilir.
      </p>
      <div className="mt-4 flex gap-2">
        {confirming ? (
          <>
            <button
              type="button"
              disabled={busy}
              onClick={onCancel}
              className="whitespace-nowrap rounded-lg bg-red-600 px-4 py-2 text-sm font-semibold text-white hover:bg-red-700 disabled:opacity-60"
            >
              Evet, iptal et
            </button>
            <button
              type="button"
              onClick={() => setConfirming(false)}
              className="rounded-lg border border-gray-300 px-4 py-2 text-sm"
            >
              Vazgeç
            </button>
            <span className="self-center text-xs text-gray-600">
              İptal de günlük hakkınızdan sayılır.
            </span>
          </>
        ) : (
          <button
            type="button"
            onClick={() => setConfirming(true)}
            className="rounded-lg border border-gray-300 px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50"
          >
            Rezervasyonu iptal et
          </button>
        )}
      </div>
    </section>
  )
}

function ListingCard({ listing, disabledReason, onReserve, busy }) {
  return (
    <li className="flex flex-col rounded-xl border border-gray-200 bg-white p-4 shadow-sm">
      <div className="flex-1">
        <p className="text-xs text-gray-500">{listing.cafeteria.name}</p>
        <h3 className="text-lg font-semibold text-gray-900">{listing.name}</h3>
        {listing.description && <p className="text-sm text-gray-600">{listing.description}</p>}
        {listing.allergens && (
          <p className="mt-1 text-xs text-amber-800">Alerjen: {listing.allergens}</p>
        )}
        <p className="mt-3">
          <span className="text-2xl font-bold text-brand-700">
            {formatTL(listing.discounted_price)}
          </span>{' '}
          <span className="text-sm text-gray-500 line-through">{formatTL(listing.normal_price)}</span>{' '}
          <span className="text-xs font-semibold text-brand-600">
            %{Number(listing.discount_rate)} indirim
          </span>
        </p>
        <p className="mt-1 text-sm text-gray-700">
          Kalan: <strong>{listing.remaining_portions}</strong> porsiyon · Teslim{' '}
          {formatTime(listing.pickup_start)}–{formatTime(listing.pickup_end)}
        </p>
      </div>
      <button
        type="button"
        disabled={Boolean(disabledReason) || busy}
        onClick={() => onReserve(listing.id)}
        title={disabledReason || undefined}
        className="mt-4 rounded-lg bg-brand-600 px-4 py-2.5 font-semibold text-white hover:bg-brand-700 disabled:cursor-not-allowed disabled:bg-gray-300 disabled:text-gray-600"
      >
        {busy ? 'Lütfen bekleyin…' : disabledReason || 'Rezerve et'}
      </button>
    </li>
  )
}

export default function StudentHomePage() {
  const [listings, setListings] = useState(null)
  const [mine, setMine] = useState(null)
  const [fetchedAt, setFetchedAt] = useState(0)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)
  const [outcome, setOutcome] = useState(null)
  const lastActiveId = useRef(null)

  const load = useCallback(async () => {
    try {
      const [l, m] = await Promise.all([getListings(), getMyReservations()])
      // Aktif rezervasyon kaybolduysa nedenini geçmişten bul: teslim mi, süre aşımı mı?
      const prev = lastActiveId.current
      if (prev && !m.active) {
        const r = m.history.find((h) => h.id === prev)
        if (r?.status === 'PICKED_UP') {
          setOutcome({ kind: 'success', text: `Teslimat tamamlandı: ${r.listing.name}. Afiyet olsun!` })
        } else if (r?.status === 'EXPIRED') {
          setOutcome({
            kind: 'info',
            text: 'Rezervasyonunuzun süresi doldu ve QR kod geçersiz hale geldi. Teslim alınmayan rezervasyonlar "teslim alınmadı" olarak kaydedilir; sık tekrarlanması rezervasyon kısıtlamasına yol açabilir.',
          })
        }
      }
      lastActiveId.current = m.active?.id ?? null
      setListings(l)
      setMine(m)
      setFetchedAt(Date.now())
    } catch (err) {
      setError(errorMessage(err))
    }
  }, [])

  useEffect(() => {
    // oxlint-disable-next-line react/set-state-in-effect -- load() state'i yalnızca await sonrasında (asenkron) günceller
    load()
  }, [load])

  const hasActive = Boolean(mine?.active)
  useEffect(() => {
    const id = setInterval(load, hasActive ? ACTIVE_POLL_MS : POLL_MS)
    return () => clearInterval(id)
  }, [load, hasActive])

  async function handleReserve(listingId) {
    setBusy(true)
    setError('')
    setNotice('')
    setOutcome(null)
    try {
      await createReservation(listingId)
      await load() // mesaj, ekran güncel veriyle yenilendikten SONRA gösterilir
      setNotice('Rezervasyonunuz oluşturuldu.')
    } catch (err) {
      setError(errorMessage(err))
      load()
    } finally {
      setBusy(false)
    }
  }

  async function handleCancel() {
    setBusy(true)
    setError('')
    try {
      await cancelReservation(mine.active.id)
      lastActiveId.current = null // kendi iptali: "süre doldu" mesajı gösterilmesin
      await load()
      setNotice('Rezervasyon iptal edildi; porsiyon tekrar diğer öğrencilere açıldı.')
    } catch (err) {
      setError(errorMessage(err))
      load()
    } finally {
      setBusy(false)
    }
  }

  if (!listings || !mine) {
    return (
      <AppShell title="Bugünün fırsatları">
        {error ? <Alert>{error}</Alert> : <Spinner />}
      </AppShell>
    )
  }

  const limitReached = mine.today_used >= mine.daily_limit
  const restricted = Boolean(mine.no_show?.restriction)
  const disabledReason = restricted
    ? 'Rezervasyon kısıtlaması'
    : mine.active
    ? 'Aktif rezervasyonunuz var'
    : limitReached
      ? 'Günlük hakkınız doldu'
      : ''

  return (
    <AppShell title="Bugünün fırsatları">
      <Alert>{error}</Alert>
      <Alert kind="success">{notice}</Alert>
      {outcome && <Alert kind={outcome.kind}>{outcome.text}</Alert>}
      <NoShowNotice status={mine.no_show} serverTime={mine.server_time} fetchedAt={fetchedAt} />

      {mine.active && (
        <ActiveReservation
          reservation={mine.active}
          serverTime={mine.server_time}
          fetchedAt={fetchedAt}
          onCancel={handleCancel}
          onExpired={load}
          busy={busy}
        />
      )}

      <p className="mb-4 text-sm text-gray-600">
        Bugün {mine.today_used}/{mine.daily_limit} rezervasyon hakkınızı kullandınız. Haklar Türkiye
        saatiyle 00:00'da yenilenir.
      </p>

      {listings.length === 0 ? (
        <div className="rounded-xl border border-dashed border-gray-300 bg-white p-6 text-center text-gray-600">
          Şu anda rezerve edilebilir yemek yok. Yemekhaneler kapanıştan yaklaşık bir saat önce
          kalan porsiyonları ekler; bu sayfa kendiliğinden yenilenir.
        </div>
      ) : (
        <ul className="grid gap-4 sm:grid-cols-2">
          {listings.map((l) => (
            <ListingCard
              key={l.id}
              listing={l}
              disabledReason={disabledReason}
              onReserve={handleReserve}
              busy={busy}
            />
          ))}
        </ul>
      )}

      {mine.history.length > 0 && (
        <section className="mt-8">
          <h2 className="mb-2 text-lg font-semibold text-gray-900">Geçmiş rezervasyonlar</h2>
          <ul className="divide-y divide-gray-200 rounded-xl border border-gray-200 bg-white">
            {mine.history.map((r) => (
              <li key={r.id} className="flex items-center justify-between gap-2 p-3 text-sm">
                <div>
                  <p className="font-medium text-gray-900">{r.listing.name}</p>
                  <p className="text-xs text-gray-500">
                    {r.listing.cafeteria.name} · {formatDateTime(r.reserved_at)} ·{' '}
                    {formatTL(r.price_snapshot)}
                  </p>
                </div>
                <Badge map={RESERVATION_STATUS} value={r.status} />
              </li>
            ))}
          </ul>
        </section>
      )}
    </AppShell>
  )
}
