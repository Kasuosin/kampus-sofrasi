import { Suspense, lazy, useCallback, useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'

import {
  addPortions,
  closeListing,
  createListing,
  getStaffContext,
  getStaffListings,
} from '../../api/meals'
import AppShell from '../../components/AppShell'
import Badge from '../../components/Badge'
import Spinner from '../../components/Spinner'
import { Alert, Button, Field } from '../../components/ui'
import { errorMessage } from '../../utils/errors'
import { LISTING_STATUS, formatTL, formatTime } from '../../utils/format'

// Kamera/QR okuma kütüphanesi büyük: yalnızca teslimat sekmesi açılınca indirilir
const DeliveryPanel = lazy(() => import('./DeliveryPanel'))

const EMPTY = {
  name: '',
  description: '',
  allergens: '',
  normal_price: '',
  total_portions: '',
  pickup_start: '',
  pickup_end: '',
  portion_weight_kg: '',
}

function previewPrice(normal, rate) {
  const n = Number(String(normal).replace(',', '.'))
  if (!n || n <= 0) return null
  return Math.round(n * (100 - rate)) / 100
}

function NewListingForm({ context, onCreated }) {
  const [cafeteriaId, setCafeteriaId] = useState(context.cafeterias[0]?.id || '')
  const [form, setForm] = useState(EMPTY)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }))
  const price = previewPrice(form.normal_price, context.discount_rate)

  async function handleSubmit(e) {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      await createListing({
        cafeteria_id: cafeteriaId,
        name: form.name,
        description: form.description || null,
        allergens: form.allergens || null,
        normal_price: String(form.normal_price).replace(',', '.'),
        total_portions: Number(form.total_portions),
        pickup_start: form.pickup_start,
        pickup_end: form.pickup_end,
        portion_weight_kg: form.portion_weight_kg
          ? String(form.portion_weight_kg).replace(',', '.')
          : null,
      })
      setForm(EMPTY)
      onCreated('İlan yayınlandı; öğrenciler şimdi görebilir.')
    } catch (err) {
      setError(
        err.response?.data?.code === 'validation_error'
          ? 'Lütfen tüm zorunlu alanları doğru doldurun (fiyat > 0, porsiyon 1–2000).'
          : errorMessage(err),
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="mb-8 rounded-2xl border border-gray-200 bg-white p-5 shadow-sm">
      <h2 className="mb-1 text-lg font-semibold text-gray-900">Kalan porsiyon ilanı</h2>
      <p className="mb-4 text-sm text-gray-600">
        Kapanıştan yaklaşık 1 saat önce kalan sıcak yemekleri girin. Saatler Türkiye saatidir
        (bugün).
      </p>
      <Alert>{error}</Alert>
      <form onSubmit={handleSubmit}>
        {context.cafeterias.length > 1 && (
          <div className="mb-4">
            <label htmlFor="cafeteria" className="mb-1 block text-sm font-medium text-gray-800">
              Yemekhane
            </label>
            <select
              id="cafeteria"
              value={cafeteriaId}
              onChange={(e) => setCafeteriaId(e.target.value)}
              className="w-full rounded-lg border border-gray-300 px-3 py-2"
            >
              {context.cafeterias.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </div>
        )}
        <Field id="name" label="Yemek adı" value={form.name} onChange={set('name')} required />
        <Field
          id="description"
          label="Açıklama (isteğe bağlı)"
          value={form.description}
          onChange={set('description')}
        />
        <Field
          id="allergens"
          label="Alerjenler (isteğe bağlı)"
          value={form.allergens}
          onChange={set('allergens')}
          hint="Örn. gluten, süt, yumurta"
        />
        <div className="grid grid-cols-2 gap-3">
          <Field
            id="normal_price"
            label="Normal fiyat (TL)"
            inputMode="decimal"
            value={form.normal_price}
            onChange={set('normal_price')}
            hint={
              price !== null
                ? `Öğrenci fiyatı: ${formatTL(price)} (%${context.discount_rate} indirim)`
                : `İndirimli fiyat otomatik hesaplanır (%${context.discount_rate}).`
            }
            required
          />
          <Field
            id="total_portions"
            label="Kalan porsiyon"
            type="number"
            min="1"
            max="2000"
            value={form.total_portions}
            onChange={set('total_portions')}
            required
          />
          <Field
            id="pickup_start"
            label="Teslim başlangıcı"
            type="time"
            value={form.pickup_start}
            onChange={set('pickup_start')}
            required
          />
          <Field
            id="pickup_end"
            label="Son teslim"
            type="time"
            value={form.pickup_end}
            onChange={set('pickup_end')}
            required
          />
        </div>
        <Field
          id="portion_weight_kg"
          label="Ölçülen porsiyon ağırlığı (kg, isteğe bağlı)"
          inputMode="decimal"
          value={form.portion_weight_kg}
          onChange={set('portion_weight_kg')}
          hint={`Boş bırakılırsa tahmini ${String(context.default_portion_weight_kg).replace('.', ',')} kg kullanılır.`}
        />
        <Button loading={loading}>İlanı yayınla</Button>
      </form>
    </section>
  )
}

function StaffListing({ item, onChanged, onError }) {
  const [count, setCount] = useState('')
  const [confirmClose, setConfirmClose] = useState(false)
  const [busy, setBusy] = useState(false)
  const open = item.status !== 'CLOSED'

  async function run(fn, message) {
    setBusy(true)
    try {
      await fn()
      onChanged(message)
    } catch (err) {
      onError(errorMessage(err))
    } finally {
      setBusy(false)
      setConfirmClose(false)
      setCount('')
    }
  }

  return (
    <li className="rounded-xl border border-gray-200 bg-white p-4 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h3 className="font-semibold text-gray-900">{item.name}</h3>
          <p className="text-xs text-gray-500">
            {item.cafeteria.name} · Teslim {formatTime(item.pickup_start)}–{formatTime(item.pickup_end)} ·{' '}
            {formatTL(item.discounted_price)}
          </p>
        </div>
        <Badge map={LISTING_STATUS} value={item.status} />
      </div>
      <dl className="mt-3 grid grid-cols-3 gap-2 text-center text-sm sm:grid-cols-5">
        {[
          ['Kalan', `${item.remaining_portions}/${item.total_portions}`],
          ['Aktif rez.', item.counts.reserved],
          ['Teslim', item.counts.picked_up],
          ['Gelmedi', item.counts.expired],
          ['İptal', item.counts.cancelled],
        ].map(([label, value]) => (
          <div key={label} className="rounded-lg bg-gray-50 p-2">
            <dt className="text-xs text-gray-500">{label}</dt>
            <dd className="font-semibold text-gray-900">{value}</dd>
          </div>
        ))}
      </dl>
      {open && (
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <label htmlFor={`add-${item.id}`} className="sr-only">
            Eklenecek porsiyon
          </label>
          <input
            id={`add-${item.id}`}
            type="number"
            min="1"
            max="500"
            placeholder="Adet"
            value={count}
            onChange={(e) => setCount(e.target.value)}
            className="w-24 rounded-lg border border-gray-300 px-2 py-1.5 text-sm"
          />
          <button
            type="button"
            disabled={busy || !Number(count)}
            onClick={() => run(() => addPortions(item.id, Number(count)), `${count} porsiyon eklendi.`)}
            className="rounded-lg border border-brand-600 px-3 py-1.5 text-sm font-medium text-brand-700 hover:bg-brand-50 disabled:opacity-50"
          >
            Porsiyon ekle
          </button>
          {confirmClose ? (
            <>
              <button
                type="button"
                disabled={busy}
                onClick={() => run(() => closeListing(item.id), 'İlan kapatıldı.')}
                className="rounded-lg bg-red-600 px-3 py-1.5 text-sm font-semibold text-white"
              >
                Evet, kapat
              </button>
              <button
                type="button"
                onClick={() => setConfirmClose(false)}
                className="rounded-lg border border-gray-300 px-3 py-1.5 text-sm"
              >
                Vazgeç
              </button>
            </>
          ) : (
            <button
              type="button"
              onClick={() => setConfirmClose(true)}
              className="ml-auto rounded-lg border border-gray-300 px-3 py-1.5 text-sm text-gray-700 hover:bg-gray-50"
            >
              İlanı kapat
            </button>
          )}
        </div>
      )}
      {open && (
        <p className="mt-2 text-xs text-gray-500">
          Porsiyon yalnızca artırılabilir (geçici kural). Kapatılan ilana yeni rezervasyon alınmaz;
          mevcut rezervasyonlar süreleri boyunca geçerlidir.
        </p>
      )}
    </li>
  )
}

export default function StaffHomePage() {
  const [context, setContext] = useState(null)
  const [listings, setListings] = useState([])
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  // Seçili sekme adreste tutulur (?sekme=): yenilemede korunur, yönetici paneliyle tutarlı
  const [params, setParams] = useSearchParams()
  const tab = params.get('sekme') === 'ilanlar' ? 'ilanlar' : 'teslimat'
  const setTab = (key) => setParams({ sekme: key }, { replace: true })

  const load = useCallback(async () => {
    try {
      const [ctx, items] = await Promise.all([getStaffContext(), getStaffListings()])
      setContext(ctx)
      setListings(items)
    } catch (err) {
      setError(errorMessage(err))
    }
  }, [])

  useEffect(() => {
    // oxlint-disable-next-line react/set-state-in-effect -- load() state'i yalnızca await sonrasında (asenkron) günceller
    load()
    const id = setInterval(load, 30000)
    return () => clearInterval(id)
  }, [load])

  const changed = (message) => {
    setError('')
    setNotice(message)
    load()
  }

  if (!context) {
    return <AppShell title="Yemekhane paneli">{error ? <Alert>{error}</Alert> : <Spinner />}</AppShell>
  }

  const tabs = [
    ['teslimat', 'QR ile teslimat'],
    ['ilanlar', 'İlanlar'],
  ]

  return (
    <AppShell title="Yemekhane paneli">
      {context.cafeterias.length === 0 ? (
        <Alert kind="info">
          Atanmış aktif bir yemekhaneniz yok. İlan oluşturmak ve teslimat yapmak için yöneticinin
          sizi bir yemekhaneye ataması gerekir.
        </Alert>
      ) : (
        <>
          <div role="tablist" aria-label="Panel bölümleri" className="mb-5 flex gap-2 border-b border-gray-200">
            {tabs.map(([key, label]) => (
              <button
                key={key}
                type="button"
                role="tab"
                aria-selected={tab === key}
                onClick={() => setTab(key)}
                className={`-mb-px border-b-2 px-4 py-2 text-sm font-semibold ${
                  tab === key
                    ? 'border-brand-600 text-brand-700'
                    : 'border-transparent text-gray-500 hover:text-gray-800'
                }`}
              >
                {label}
              </button>
            ))}
          </div>
          {tab === 'teslimat' && (
            <Suspense fallback={<Spinner />}>
              <DeliveryPanel cafeterias={context.cafeterias} />
            </Suspense>
          )}
        </>
      )}

      {tab === 'ilanlar' && (
        <>
          <Alert>{error}</Alert>
          <Alert kind="success">{notice}</Alert>
          {context.cafeterias.length > 0 && <NewListingForm context={context} onCreated={changed} />}
          <h2 className="mb-2 text-lg font-semibold text-gray-900">Bugünün ilanları</h2>
          {listings.length === 0 ? (
            <p className="text-sm text-gray-600">Bugün henüz ilan oluşturulmadı.</p>
          ) : (
            <ul className="space-y-3">
              {listings.map((item) => (
                <StaffListing
                  key={item.id}
                  item={item}
                  onChanged={changed}
                  onError={(m) => {
                    setNotice('')
                    setError(m)
                  }}
                />
              ))}
            </ul>
          )}
        </>
      )}
    </AppShell>
  )
}
