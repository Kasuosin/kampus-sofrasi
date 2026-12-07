import { useCallback, useEffect, useState } from 'react'

import { getDeliveries, verifyDelivery } from '../../api/meals'
import QrScanner from '../../components/QrScanner'
import { errorCode, errorMessage } from '../../utils/errors'
import { formatTL, formatTime } from '../../utils/format'

const RESULT_TITLES = {
  qr_invalid: 'Geçersiz QR',
  qr_already_used: 'Daha önce kullanıldı',
  qr_expired: 'Süresi dolmuş',
  reservation_cancelled: 'İptal edilmiş rezervasyon',
  wrong_cafeteria: 'Yanlış yemekhane',
  qr_revoked: 'Geçersiz QR',
  too_many_failed_scans: 'Çok fazla geçersiz deneme',
  not_assigned: 'Yetkiniz yok',
}

const STYLES = {
  success: 'border-brand-500 bg-brand-50 text-brand-700',
  warning: 'border-amber-400 bg-amber-50 text-amber-900',
  error: 'border-red-400 bg-red-50 text-red-800',
}

function Result({ result }) {
  if (!result) {
    return (
      <div className="rounded-xl border-2 border-dashed border-gray-200 p-5 text-center text-sm text-gray-500">
        Okutma sonucu burada görünecek.
      </div>
    )
  }
  return (
    <div
      role="status"
      aria-live="assertive"
      data-testid="delivery-result"
      className={`rounded-xl border-2 p-5 text-center ${STYLES[result.kind]}`}
    >
      <p className="text-2xl font-extrabold">{result.title}</p>
      <p className="mt-1 text-base">{result.detail}</p>
    </div>
  )
}

export default function DeliveryPanel({ cafeterias }) {
  const [cafeteriaId, setCafeteriaId] = useState(cafeterias[0]?.id || '')
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState(false)
  const [manual, setManual] = useState('')
  const [history, setHistory] = useState([])

  const loadHistory = useCallback(async () => {
    if (!cafeteriaId) return
    try {
      setHistory(await getDeliveries(cafeteriaId))
    } catch {
      /* geçmiş yüklenemezse teslimat yine çalışır */
    }
  }, [cafeteriaId])

  useEffect(() => {
    // oxlint-disable-next-line react/set-state-in-effect -- loadHistory() state'i await sonrasında günceller
    loadHistory()
  }, [loadHistory])

  const handleCode = useCallback(
    async (code) => {
      if (!code.trim() || busy) return
      setBusy(true)
      try {
        const d = await verifyDelivery(cafeteriaId, code.trim())
        setResult({
          kind: 'success',
          title: 'TESLİM EDİN',
          detail: `${d.meal_name} · ${formatTL(d.price)} · ${formatTime(d.delivered_at)}`,
        })
        setManual('')
        loadHistory()
      } catch (err) {
        const c = errorCode(err)
        setResult({
          kind: c === 'qr_already_used' ? 'warning' : 'error',
          title: RESULT_TITLES[c] || 'Doğrulanamadı',
          detail: errorMessage(err),
        })
      } finally {
        setBusy(false)
      }
    },
    [busy, cafeteriaId, loadHistory],
  )

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <section className="rounded-2xl border border-gray-200 bg-white p-5 shadow-sm">
        <h2 className="mb-1 text-lg font-semibold text-gray-900">QR ile teslimat</h2>
        <p className="mb-4 text-sm text-gray-600">
          Öğrencinin ekranındaki QR'ı okutun. Kontroller başarılıysa teslimat otomatik kaydedilir.
        </p>
        {cafeterias.length > 1 && (
          <div className="mb-4">
            <label htmlFor="delivery-cafeteria" className="mb-1 block text-sm font-medium text-gray-800">
              Şu an bulunduğunuz yemekhane
            </label>
            <select
              id="delivery-cafeteria"
              value={cafeteriaId}
              onChange={(e) => {
                setCafeteriaId(e.target.value)
                setResult(null)
              }}
              className="w-full rounded-lg border border-gray-300 px-3 py-2"
            >
              {cafeterias.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </div>
        )}
        <QrScanner onScan={handleCode} busy={busy} />

        <form
          className="mx-auto mt-5 max-w-sm"
          onSubmit={(e) => {
            e.preventDefault()
            handleCode(manual)
          }}
        >
          <label htmlFor="manual-code" className="mb-1 block text-sm font-medium text-gray-800">
            Kodu elle gir
          </label>
          <div className="flex gap-2">
            <input
              id="manual-code"
              value={manual}
              onChange={(e) => setManual(e.target.value)}
              placeholder="ABCD-EFGH"
              autoComplete="off"
              autoCapitalize="characters"
              spellCheck="false"
              className="min-w-0 flex-1 rounded-lg border border-gray-300 px-3 py-2 font-mono uppercase tracking-widest"
            />
            <button
              type="submit"
              disabled={busy || manual.trim().length < 4}
              className="whitespace-nowrap rounded-lg bg-brand-600 px-4 py-2 font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
            >
              {busy ? 'Kontrol…' : 'Doğrula'}
            </button>
          </div>
        </form>
      </section>

      <section className="space-y-4">
        <Result result={result} />
        <div className="rounded-2xl border border-gray-200 bg-white p-5 shadow-sm">
          <h2 className="mb-2 text-lg font-semibold text-gray-900">
            Bugünkü teslimatlar <span className="text-gray-500">({history.length})</span>
          </h2>
          {history.length === 0 ? (
            <p className="text-sm text-gray-600">Bugün henüz teslimat yapılmadı.</p>
          ) : (
            <ul className="divide-y divide-gray-100 text-sm" data-testid="delivery-history">
              {history.map((h) => (
                <li key={h.reservation_id} className="flex flex-col gap-0.5 py-2 sm:flex-row sm:justify-between sm:gap-2">
                  <span className="text-gray-900">
                    <span className="font-mono text-gray-500">{formatTime(h.delivered_at)}</span>{' '}
                    {h.meal_name}
                  </span>
                  <span className="whitespace-nowrap text-gray-600">
                    {formatTL(h.price)}
                    {h.delivered_by && <span className="text-gray-400"> · {h.delivered_by}</span>}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </section>
    </div>
  )
}
