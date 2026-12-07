/**
 * Biçimlendirme. Tüm saatler, tarayıcının saat diliminden bağımsız olarak TÜRKİYE SAATİ ile
 * gösterilir (sunucu UTC gönderir).
 */
const TZ = 'Europe/Istanbul'

const timeFmt = new Intl.DateTimeFormat('tr-TR', { timeZone: TZ, hour: '2-digit', minute: '2-digit' })
const dateTimeFmt = new Intl.DateTimeFormat('tr-TR', {
  timeZone: TZ,
  day: '2-digit',
  month: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
})
const tlFmt = new Intl.NumberFormat('tr-TR', { style: 'currency', currency: 'TRY' })

export const formatTime = (iso) => timeFmt.format(new Date(iso))
export const formatDateTime = (iso) => dateTimeFmt.format(new Date(iso))
/** API para alanlarını metin ("40.00") olarak gönderir; yalnızca gösterim için sayıya çevrilir. */
export const formatTL = (value) => tlFmt.format(Number(value))

export function formatCountdown(ms) {
  if (ms <= 0) return '00:00'
  const total = Math.floor(ms / 1000)
  const m = String(Math.floor(total / 60)).padStart(2, '0')
  const s = String(total % 60).padStart(2, '0')
  return `${m}:${s}`
}

export const RESERVATION_STATUS = {
  RESERVED: { label: 'Aktif', style: 'bg-brand-100 text-brand-700' },
  PICKED_UP: { label: 'Teslim alındı', style: 'bg-blue-100 text-blue-800' },
  CANCELLED: { label: 'İptal edildi', style: 'bg-gray-100 text-gray-700' },
  EXPIRED: { label: 'Süresi doldu', style: 'bg-amber-100 text-amber-800' },
}

export const LISTING_STATUS = {
  ACTIVE: { label: 'Açık', style: 'bg-brand-100 text-brand-700' },
  SOLD_OUT: { label: 'Tükendi', style: 'bg-amber-100 text-amber-800' },
  CLOSED: { label: 'Kapandı', style: 'bg-gray-100 text-gray-700' },
}

const dateTimeLongFmt = new Intl.DateTimeFormat('tr-TR', {
  timeZone: TZ,
  day: '2-digit',
  month: 'long',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
})
/** "10 Aralık 2026 19:21" (Türkiye saati) */
export const formatDateTimeLong = (iso) => dateTimeLongFmt.format(new Date(iso))
