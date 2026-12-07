import { QRCodeSVG } from 'qrcode.react'
import { useEffect, useState } from 'react'

import { getReservationQr } from '../api/meals'
import { errorMessage } from '../utils/errors'

/**
 * Teslimat QR'ı (indirimli rezervasyon veya askıda öğün; loadQr ile kaynak seçilir).
 * QR yalnızca rastgele bir token içerir (kişisel veri yok).
 * Süre dolunca QR gizlenir; geçerlilik sunucu tarafından da ayrıca kontrol edilir.
 */
export default function ReservationQr({ reservationId, expired, loadQr = getReservationQr }) {
  const [qr, setQr] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    loadQr(reservationId)
      .then((data) => active && setQr(data))
      .catch((err) => active && setError(errorMessage(err)))
    return () => {
      active = false
    }
  }, [reservationId, loadQr])

  if (error) {
    return <p className="rounded-lg bg-red-50 p-3 text-sm text-red-800">{error}</p>
  }
  if (!qr) {
    return <div className="mx-auto h-56 w-56 animate-pulse rounded-xl bg-gray-100" aria-label="QR yükleniyor" />
  }

  return (
    <div className="flex flex-col items-center">
      <div
        className={`relative rounded-xl border-4 p-3 ${expired ? 'border-gray-300' : 'border-brand-500'} bg-white`}
      >
        <QRCodeSVG
          value={qr.qr_payload}
          size={208}
          level="M"
          marginSize={2}
          className={expired ? 'opacity-10 blur-sm' : ''}
          aria-label="Teslimat QR kodu"
          role="img"
        />
        {expired && (
          <p className="absolute inset-0 flex items-center justify-center p-4 text-center text-sm font-semibold text-gray-800">
            QR kodun süresi doldu
          </p>
        )}
      </div>
      <p className="mt-3 text-xs text-gray-500">Kamera okuyamazsa görevliye bu kodu söyleyin:</p>
      <p
        className={`font-mono text-2xl font-bold tracking-widest ${expired ? 'text-gray-400 line-through' : 'text-gray-900'}`}
        data-testid="manual-code"
      >
        {qr.manual_code}
      </p>
    </div>
  )
}
