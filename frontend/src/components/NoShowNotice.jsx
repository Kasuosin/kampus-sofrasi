import useCountdown from '../hooks/useCountdown'
import { formatDateTimeLong } from '../utils/format'

/** "5 gün 3 saat", "2 saat 14 dakika", "12 dakika" */
function remainingText(ms) {
  const totalMin = Math.ceil(ms / 60000)
  const days = Math.floor(totalMin / 1440)
  const hours = Math.floor((totalMin % 1440) / 60)
  const mins = totalMin % 60
  if (days > 0) return `${days} gün${hours ? ` ${hours} saat` : ''}`
  if (hours > 0) return `${hours} saat${mins ? ` ${mins} dakika` : ''}`
  return `${Math.max(1, mins)} dakika`
}

function Dots({ count, threshold }) {
  return (
    <span className="inline-flex gap-1 align-middle" aria-hidden>
      {Array.from({ length: threshold }, (_, i) => (
        <span key={i} className={`h-2.5 w-2.5 rounded-full ${i < count ? 'bg-amber-500' : 'bg-gray-300'}`} />
      ))}
    </span>
  )
}

/**
 * Öğrenci ana sayfasında HER ZAMAN görünen no-show bilgilendirmesi (dok. §10.2):
 * sayaç, eşik, kısıtlamanın başlangıcı/bitişi ve kalan süre. Askıda Öğün etkilenmez.
 */
export default function NoShowNotice({ status, serverTime, fetchedAt }) {
  const restriction = status?.restriction
  const remaining = useCountdown(restriction?.ends_at, serverTime, fetchedAt)
  if (!status) return null
  const { count, threshold, window_days: windowDays, restriction_days: days } = status

  if (restriction && remaining > 0) {
    return (
      <section role="alert" aria-labelledby="ns-title" className="mb-4 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-900">
        <h2 id="ns-title" className="flex items-center gap-2 font-semibold">
          <span aria-hidden className="flex h-5 w-5 items-center justify-center rounded-full bg-red-600 text-xs font-bold text-white">!</span>
          İndirimli rezervasyon hakkınız geçici olarak kısıtlandı
        </h2>
        <p className="mt-2">
          Son {windowDays} gün içinde {restriction.no_show_count ?? threshold} rezervasyonunuzu teslim almadığınız için {days} gün boyunca
          indirimli yemek rezervasyonu yapamazsınız.
        </p>
        <dl className="mt-3 grid gap-2 sm:grid-cols-3">
          <div className="rounded-lg bg-white/70 px-3 py-2">
            <dt className="text-xs text-red-700">Başlangıç</dt>
            <dd className="font-semibold">{formatDateTimeLong(restriction.starts_at)}</dd>
          </div>
          <div className="rounded-lg bg-white/70 px-3 py-2">
            <dt className="text-xs text-red-700">Bitiş</dt>
            <dd className="font-semibold">{formatDateTimeLong(restriction.ends_at)}</dd>
          </div>
          <div className="rounded-lg bg-white/70 px-3 py-2">
            <dt className="text-xs text-red-700">Kalan süre</dt>
            <dd className="font-semibold">{remainingText(remaining)}</dd>
          </div>
        </dl>
        <p className="mt-3 text-xs">
          <strong>Askıda Öğün hakkınız etkilenmez.</strong> Kısıtlama bitişte kendiliğinden kalkar. Bir hata olduğunu düşünüyorsanız
          yemekhane yönetimine başvurun; yönetici kaydı düzeltebilir.
        </p>
      </section>
    )
  }

  if (count > 0) {
    const left = threshold - count
    return (
      <section role="status" aria-labelledby="ns-title" className="mb-4 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
        <h2 id="ns-title" className="flex flex-wrap items-center gap-2 font-semibold">
          <span aria-hidden className="flex h-5 w-5 items-center justify-center rounded-full bg-amber-500 text-xs font-bold text-white">!</span>
          Teslim alınmayan rezervasyon: {count}/{threshold}
          <Dots count={count} threshold={threshold} />
        </h2>
        <p className="mt-2">
          Son {windowDays} gün içinde {count} rezervasyonunuzu teslim almadınız.{' '}
          {left === 1 ? 'Bir tane daha' : `${left} tane daha`} olursa {days} gün boyunca indirimli rezervasyon yapamazsınız.
        </p>
        <p className="mt-1 text-xs">
          {status.next_drop_at && <>En eski kayıt {formatDateTimeLong(status.next_drop_at)} tarihinde sayımdan düşecek. </>}
          Gelemeyecekseniz rezervasyonu iptal edin: <strong>iptal no-show sayılmaz.</strong> Askıda Öğün bu kurala dahil değildir.
        </p>
      </section>
    )
  }

  return (
    <p className="mb-4 flex flex-wrap items-center gap-2 rounded-lg border border-gray-200 bg-white px-3 py-2 text-xs text-gray-600">
      <Dots count={0} threshold={threshold} />
      <span>
        Teslim alınmayan rezervasyon: 0/{threshold} (son {windowDays} gün). {threshold} kez teslim alınmayan rezervasyon {days} gün
        kısıtlamaya yol açar; zamanında iptal etmek sayılmaz.
      </span>
    </p>
  )
}
