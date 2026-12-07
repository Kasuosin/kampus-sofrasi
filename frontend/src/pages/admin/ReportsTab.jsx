import { useEffect, useMemo, useState } from 'react'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

import { downloadReportCsv, getReport, listCafeterias } from '../../api/admin'
import Spinner from '../../components/Spinner'
import { Alert } from '../../components/ui'
import { errorMessage } from '../../utils/errors'
import { formatTL } from '../../utils/format'
import { Btn, Card, Stat, Table, Td } from './common'
import { useAction } from './helpers'

/*
 * Grafik kuralları (dataviz Skill'i ile belirlendi):
 * - Renkler kimlik içindir ve doğrulayıcıyla denetlendi: mavi #257de0 + turuncu #f47230 ve
 *   mavi #257de0 + su yeşili #00b894 çiftleri renk körlüğü ayrımı ve normal görüş eşiğinden geçer.
 *   Turuncu/su yeşili beyaz zeminde 3:1'in altında kaldığı için her grafiğin lejantı ve
 *   "Tablo" görünümü vardır (değer yalnızca renge veya ipucuna bağlı kalmaz).
 * - Tek y ekseni, ince işaretler, açık renk düz ızgara, yığılmış parçalar arasında 2px zemin boşluğu.
 * - Bir varlığın rengi filtreyle değişmez (indirimli her zaman mavi, askıda öğün her zaman turuncu).
 */
const C = {
  blue: '#257de0',
  orange: '#f47230',
  aqua: '#00b894',
  grid: '#e7e7e7',
  axis: '#c2c2c2',
  ink2: '#666666',
}

const TZ = 'Europe/Istanbul'
const isoToday = () => new Intl.DateTimeFormat('en-CA', { timeZone: TZ }).format(new Date())
const addDays = (iso, n) => {
  const d = new Date(`${iso}T12:00:00Z`)
  d.setUTCDate(d.getUTCDate() + n)
  return d.toISOString().slice(0, 10)
}
const daysBetween = (a, b) => Math.round((new Date(`${b}T12:00:00Z`) - new Date(`${a}T12:00:00Z`)) / 86400000) + 1

const PRESETS = [
  ['7', 'Son 7 gün', () => [addDays(isoToday(), -6), isoToday(), 'day']],
  ['30', 'Son 30 gün', () => [addDays(isoToday(), -29), isoToday(), 'day']],
  ['month', 'Bu ay', () => [`${isoToday().slice(0, 8)}01`, isoToday(), 'day']],
  ['90', 'Son 90 gün', () => [addDays(isoToday(), -89), isoToday(), 'week']],
  ['365', 'Son 12 ay', () => [`${addDays(isoToday(), -334).slice(0, 8)}01`, isoToday(), 'month']],
]
const GRAN = [
  ['day', 'Gün'],
  ['week', 'Hafta'],
  ['month', 'Ay'],
]
const MAX_DAY_BUCKETS = 92

const MONTHS = ['Oca', 'Şub', 'Mar', 'Nis', 'May', 'Haz', 'Tem', 'Ağu', 'Eyl', 'Eki', 'Kas', 'Ara']
function periodLabel(iso, gran, long = false) {
  const [y, m, d] = iso.split('-')
  if (gran === 'month') return `${MONTHS[Number(m) - 1]} ${y}`
  if (gran === 'week') return long ? `${d}.${m}.${y} haftası` : `${d} ${MONTHS[Number(m) - 1]}`
  return long ? `${d}.${m}.${y}` : `${d}.${m}`
}

const kgFmt = new Intl.NumberFormat('tr-TR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })
const intFmt = new Intl.NumberFormat('tr-TR')
const kg = (v) => `${kgFmt.format(Number(v))} kg`
const pct = (v) => (v == null ? '—' : `%${intFmt.format(Math.round(v * 1000) / 10)}`)

// Lejant, serilerin çizim sırasını izler (Recharts 3 varsayılanı alfabetiktir)
const SERIES_ORDER = ['discounted_delivered', 'suspended_delivered', 'kg_measured', 'kg_estimated']
const legendSort = (item) => SERIES_ORDER.indexOf(item.dataKey)
const legendStyle = { fontSize: 12, color: C.ink2, paddingBottom: 8 }

const axisProps = {
  tick: { fill: C.ink2, fontSize: 12 },
  tickLine: false,
  axisLine: { stroke: C.axis },
}

function ChartTooltip({ active, payload, label, gran, unit }) {
  if (!active || !payload?.length) return null
  return (
    <div className="rounded-lg border border-gray-200 bg-white px-3 py-2 text-xs shadow-md">
      <p className="mb-1 font-semibold text-gray-900">{gran ? periodLabel(label, gran, true) : label}</p>
      {payload.map((p) => (
        <p key={p.dataKey} className="flex items-center gap-2 text-gray-700">
          <span className="inline-block h-2.5 w-2.5 rounded-sm" style={{ background: p.color }} aria-hidden />
          {p.name}: <span className="font-semibold tabular-nums text-gray-900">{unit === 'kg' ? kg(p.value) : intFmt.format(p.value)}</span>
        </p>
      ))}
    </div>
  )
}

/** Grafik kartı: başlık, Grafik/Tablo geçişi. Yazdırırken grafik gösterilir. */
function ChartCard({ title, subtitle, table, children }) {
  const [asTable, setAsTable] = useState(false)
  return (
    <section className="mb-6 break-inside-avoid rounded-2xl border border-gray-200 bg-white p-4 shadow-sm sm:p-5 print:shadow-none">
      <div className="mb-3 flex flex-wrap items-start justify-between gap-2">
        <div>
          <h2 className="text-base font-semibold text-gray-900 sm:text-lg">{title}</h2>
          {subtitle && <p className="text-xs text-gray-500">{subtitle}</p>}
        </div>
        <div role="group" aria-label={`${title} görünümü`} className="flex rounded-lg border border-gray-300 text-xs font-semibold print:hidden">
          {[
            [false, 'Grafik'],
            [true, 'Tablo'],
          ].map(([v, l]) => (
            <button
              key={l}
              type="button"
              aria-pressed={asTable === v}
              onClick={() => setAsTable(v)}
              className={`px-3 py-1 first:rounded-l-lg last:rounded-r-lg ${asTable === v ? 'bg-gray-900 text-white' : 'text-gray-700 hover:bg-gray-50'}`}
            >
              {l}
            </button>
          ))}
        </div>
      </div>
      {asTable ? table : children}
    </section>
  )
}

function Filters({ value, onChange, cafeterias, busy }) {
  const [custom, setCustom] = useState({ from: value.from, to: value.to })
  const span = daysBetween(value.from, value.to)
  function applyPreset(key) {
    const p = PRESETS.find(([k]) => k === key)
    if (!p) return onChange({ ...value, preset: 'custom' })
    const [from, to, granularity] = p[2]()
    setCustom({ from, to })
    onChange({ ...value, preset: key, from, to, granularity })
  }
  function applyCustom(e) {
    e.preventDefault()
    if (!custom.from || !custom.to || custom.to < custom.from) return
    const days = daysBetween(custom.from, custom.to)
    const granularity = value.granularity === 'day' && days > MAX_DAY_BUCKETS ? 'week' : value.granularity
    onChange({ ...value, preset: 'custom', ...custom, granularity })
  }
  return (
    <div className="mb-5 rounded-2xl border border-gray-200 bg-white p-4 print:hidden">
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="text-sm">
          <label htmlFor="rep-period" className="mb-1 block font-medium text-gray-800">Dönem</label>
          <select id="rep-period" className="w-full rounded-lg border border-gray-300 px-3 py-2" value={value.preset} onChange={(e) => applyPreset(e.target.value)}>
            {PRESETS.map(([k, l]) => (
              <option key={k} value={k}>
                {l}
              </option>
            ))}
            <option value="custom">Özel tarih aralığı</option>
          </select>
        </div>
        <div className="text-sm">
          <label htmlFor="rep-cafe" className="mb-1 block font-medium text-gray-800">Yemekhane</label>
          <select
            id="rep-cafe"
            className="w-full rounded-lg border border-gray-300 px-3 py-2"
            value={value.cafeteria_id}
            onChange={(e) => onChange({ ...value, cafeteria_id: e.target.value })}
          >
            <option value="">Tüm yemekhaneler</option>
            {cafeterias.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
                {c.is_active ? '' : ' (pasif)'}
              </option>
            ))}
          </select>
        </div>
        <div className="text-sm">
          <span className="mb-1 block font-medium text-gray-800">Gruplama</span>
          <div role="group" aria-label="Gruplama" className="flex rounded-lg border border-gray-300">
            {GRAN.map(([k, l]) => {
              const disabled = k === 'day' && span > MAX_DAY_BUCKETS
              return (
                <button
                  key={k}
                  type="button"
                  disabled={disabled}
                  title={disabled ? `Günlük gruplama en fazla ${MAX_DAY_BUCKETS} gün için kullanılabilir` : undefined}
                  aria-pressed={value.granularity === k}
                  onClick={() => onChange({ ...value, granularity: k })}
                  className={`flex-1 px-3 py-2 font-semibold first:rounded-l-lg last:rounded-r-lg disabled:cursor-not-allowed disabled:opacity-40 ${
                    value.granularity === k ? 'bg-gray-900 text-white' : 'text-gray-700 hover:bg-gray-50'
                  }`}
                >
                  {l}
                </button>
              )
            })}
          </div>
        </div>
        <div className="flex items-end">{busy && <span className="text-sm text-gray-500">Yükleniyor…</span>}</div>
      </div>
      {value.preset === 'custom' && (
        <form onSubmit={applyCustom} className="mt-3 flex flex-wrap items-end gap-3 border-t border-gray-100 pt-3">
          <label className="text-sm">
            <span className="mb-1 block font-medium text-gray-800">Başlangıç</span>
            <input type="date" className="rounded-lg border border-gray-300 px-3 py-2" value={custom.from} max={isoToday()} onChange={(e) => setCustom({ ...custom, from: e.target.value })} />
          </label>
          <label className="text-sm">
            <span className="mb-1 block font-medium text-gray-800">Bitiş</span>
            <input type="date" className="rounded-lg border border-gray-300 px-3 py-2" value={custom.to} max={isoToday()} onChange={(e) => setCustom({ ...custom, to: e.target.value })} />
          </label>
          <Btn type="submit" variant="secondary" className="py-2">
            Uygula
          </Btn>
          {custom.from && custom.to && custom.to < custom.from && <p className="text-sm text-red-700">Bitiş tarihi başlangıçtan önce olamaz.</p>}
        </form>
      )}
    </div>
  )
}

export default function ReportsTab() {
  const [filters, setFilters] = useState(() => {
    const [from, to, granularity] = PRESETS[1][2]()
    return { preset: '30', from, to, granularity, cafeteria_id: '' }
  })
  const [cafeterias, setCafeterias] = useState([])
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const csv = useAction()

  const params = useMemo(() => {
    const p = { from: filters.from, to: filters.to, granularity: filters.granularity }
    if (filters.cafeteria_id) p.cafeteria_id = filters.cafeteria_id
    return p
  }, [filters])

  useEffect(() => {
    listCafeterias().then(setCafeterias).catch(() => {})
  }, [])

  useEffect(() => {
    let cancelled = false
    // Önceki rapor yenilenirken soluk gösterilir (yerleşim zıplamaz)
    // oxlint-disable-next-line react/set-state-in-effect
    setLoading(true)
    getReport(params)
      .then((d) => {
        if (!cancelled) {
          setData(d)
          setError('')
        }
      })
      .catch((e) => !cancelled && setError(errorMessage(e)))
      .finally(() => !cancelled && setLoading(false))
    return () => {
      cancelled = true
    }
  }, [params])

  const cafeName = filters.cafeteria_id ? cafeterias.find((c) => c.id === filters.cafeteria_id)?.name : 'Tüm yemekhaneler'
  const gran = filters.granularity

  return (
    <>
      <Filters value={filters} onChange={setFilters} cafeterias={cafeterias} busy={loading && !!data} />
      {error && <Alert>{error}</Alert>}
      {!data && !error && <Spinner />}
      {data && (
        <div className={loading ? 'opacity-60 transition-opacity' : 'transition-opacity'}>
          <ReportBody data={data} gran={gran} cafeName={cafeName} params={params} csv={csv} />
        </div>
      )}
    </>
  )
}

function ReportBody({ data, gran, cafeName, params, csv }) {
  const { waste, discounted: d, suspended: s, donations } = data
  const series = data.series.map((x) => ({
    ...x,
    kg_measured: Number(x.kg_measured),
    kg_estimated: Number(x.kg_estimated),
  }))
  const cafes = data.by_cafeteria
  const granText = GRAN.find(([k]) => k === gran)[1].toLowerCase()
  const rangeText = `${periodLabel(data.params.from, 'day', true)} – ${periodLabel(data.params.to, 'day', true)}`

  return (
    <>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2 print:hidden">
        <p className="text-sm text-gray-600">
          <span className="font-semibold text-gray-900">{rangeText}</span> · {cafeName} · {granText} bazında · Türkiye saati
        </p>
        <div className="flex gap-2">
          <Btn variant="secondary" disabled={csv.busy} onClick={() => csv.run(() => downloadReportCsv(params))}>
            {csv.busy ? 'Hazırlanıyor…' : 'CSV indir'}
          </Btn>
          <Btn variant="secondary" onClick={() => window.print()} title="Yazdırma penceresinde hedef olarak “PDF olarak kaydet”i seçin">
            Yazdır / PDF
          </Btn>
        </div>
      </div>
      {csv.message?.kind === 'error' && <Alert>{csv.message.text}</Alert>}

      {/* Yazdırma başlığı (yalnızca çıktıda) */}
      <div className="mb-4 hidden print:block">
        <h1 className="text-xl font-bold">Dinamik Yemek İsrafı ve Askıda Öğün Ağı – Dönem Raporu</h1>
        <p className="text-sm">
          {rangeText} · {cafeName} · {granText} bazında
        </p>
      </div>

      <div className="mb-3 grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat
          label="Önlenen israf"
          value={kg(waste.kg_total)}
          hint={`${kg(waste.kg_measured)} ölçülmüş · ${kg(waste.kg_estimated)} tahmini`}
        />
        <Stat label="Teslim edilen porsiyon" value={intFmt.format(data.total_portions_delivered)} hint={`${intFmt.format(d.delivered)} indirimli · ${intFmt.format(s.delivered)} askıda öğün`} />
        <Stat label="Kurtarma oranı" value={pct(d.rescue_rate)} hint={`${intFmt.format(d.offered_portions)} porsiyon sunuldu`} />
        <Stat label="Teslim alınmayan" value={intFmt.format(d.no_shows)} hint={`Rezervasyonların ${pct(d.reservations ? d.no_shows / d.reservations : null)} kadarı`} />
      </div>
      {waste.is_estimate && (
        <p className="mb-5 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
          <strong>Tahmini değer:</strong> {kg(waste.kg_estimated)} ({intFmt.format(waste.portions_estimated)} porsiyon) gerçek tartım değildir; ağırlığı girilmemiş ilanlarda
          varsayılan porsiyon ağırlığıyla hesaplanmıştır. Ölçülmüş: {kg(waste.kg_measured)} ({intFmt.format(waste.portions_measured)} porsiyon). Askıda öğünler ve teslim
          alınmayan rezervasyonlar israf hesabına dahil değildir.
        </p>
      )}

      <ChartCard
        title="Teslim edilen porsiyon"
        subtitle="İndirimli yemek ve Askıda Öğün ayrı gösterilir"
        table={
          <Table head={['Dönem', 'İndirimli', 'Askıda öğün', 'Toplam']}>
            {series.map((x) => (
              <tr key={x.period}>
                <Td>{periodLabel(x.period, gran, true)}</Td>
                <Td className="tabular-nums">{x.discounted_delivered}</Td>
                <Td className="tabular-nums">{x.suspended_delivered}</Td>
                <Td className="tabular-nums font-semibold">{x.discounted_delivered + x.suspended_delivered}</Td>
              </tr>
            ))}
          </Table>
        }
      >
        <div className="h-64 sm:h-72">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={series} margin={{ top: 4, right: 4, left: 0, bottom: 0 }} barCategoryGap="20%">
              <CartesianGrid vertical={false} stroke={C.grid} />
              <XAxis dataKey="period" tickFormatter={(v) => periodLabel(v, gran)} minTickGap={12} {...axisProps} />
              <YAxis allowDecimals={false} width={48} {...axisProps} axisLine={false} />
              <Tooltip content={<ChartTooltip gran={gran} />} cursor={{ fill: 'rgba(0,0,0,0.04)' }} />
              <Legend itemSorter={legendSort} verticalAlign="top" align="left" iconType="square" iconSize={10} wrapperStyle={legendStyle} />
              <Bar dataKey="discounted_delivered" name="İndirimli yemek" stackId="a" fill={C.blue} stroke="#fff" strokeWidth={1} maxBarSize={36} isAnimationActive={false} />
              <Bar dataKey="suspended_delivered" name="Askıda öğün" stackId="a" fill={C.orange} stroke="#fff" strokeWidth={1} radius={[4, 4, 0, 0]} maxBarSize={36} isAnimationActive={false} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </ChartCard>

      <ChartCard
        title="Önlenen gıda israfı (kg)"
        subtitle="Yalnızca teslim edilen indirimli porsiyonlar · tahmini kısım gerçek tartım değildir"
        table={
          <Table head={['Dönem', 'Ölçülmüş kg', 'Tahmini kg', 'Toplam kg']}>
            {series.map((x) => (
              <tr key={x.period}>
                <Td>{periodLabel(x.period, gran, true)}</Td>
                <Td className="tabular-nums">{kgFmt.format(x.kg_measured)}</Td>
                <Td className="tabular-nums">{kgFmt.format(x.kg_estimated)}</Td>
                <Td className="tabular-nums font-semibold">{kgFmt.format(x.kg_measured + x.kg_estimated)}</Td>
              </tr>
            ))}
          </Table>
        }
      >
        <div className="h-64 sm:h-72">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={series} margin={{ top: 4, right: 4, left: 0, bottom: 0 }} barCategoryGap="20%">
              <CartesianGrid vertical={false} stroke={C.grid} />
              <XAxis dataKey="period" tickFormatter={(v) => periodLabel(v, gran)} minTickGap={12} {...axisProps} />
              <YAxis width={48} {...axisProps} axisLine={false} tickFormatter={(v) => kgFmt.format(v)} />
              <Tooltip content={<ChartTooltip gran={gran} unit="kg" />} cursor={{ fill: 'rgba(0,0,0,0.04)' }} />
              <Legend itemSorter={legendSort} verticalAlign="top" align="left" iconType="square" iconSize={10} wrapperStyle={legendStyle} />
              <Bar dataKey="kg_measured" name="Ölçülmüş (tartım)" stackId="k" fill={C.blue} stroke="#fff" strokeWidth={1} maxBarSize={36} isAnimationActive={false} />
              <Bar dataKey="kg_estimated" name="Tahmini (varsayılan ağırlık)" stackId="k" fill={C.aqua} stroke="#fff" strokeWidth={1} radius={[4, 4, 0, 0]} maxBarSize={36} isAnimationActive={false} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </ChartCard>

      <ChartCard
        title="Yemekhane karşılaştırması"
        subtitle="Teslim edilen porsiyon; ayrıntılar tablo görünümünde"
        table={
          <Table head={['Yemekhane', 'Sunulan', 'İndirimli teslim', 'Kurtarma', 'Ölçülmüş kg', 'Tahmini kg', 'Askıda öğün']}>
            {cafes.map((c) => (
              <tr key={c.cafeteria_id}>
                <Td className="font-medium">{c.name}</Td>
                <Td className="tabular-nums">{c.offered_portions}</Td>
                <Td className="tabular-nums">{c.discounted_delivered}</Td>
                <Td className="tabular-nums">{pct(c.rescue_rate)}</Td>
                <Td className="tabular-nums">{kgFmt.format(Number(c.kg_measured))}</Td>
                <Td className="tabular-nums">{kgFmt.format(Number(c.kg_estimated))}</Td>
                <Td className="tabular-nums">{c.suspended_delivered}</Td>
              </tr>
            ))}
          </Table>
        }
      >
        {cafes.length === 0 ? (
          <p className="py-6 text-center text-sm text-gray-500">Bu dönemde kayıt yok.</p>
        ) : (
          <div style={{ height: cafes.length * 44 + 56 }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={cafes} layout="vertical" margin={{ top: 4, right: 12, left: 0, bottom: 0 }} barCategoryGap="25%">
                <CartesianGrid horizontal={false} stroke={C.grid} />
                <XAxis type="number" allowDecimals={false} {...axisProps} />
                <YAxis type="category" dataKey="name" width={130} {...axisProps} tick={{ fill: C.ink2, fontSize: 12 }} />
                <Tooltip content={<ChartTooltip />} cursor={{ fill: 'rgba(0,0,0,0.04)' }} />
                <Legend itemSorter={legendSort} verticalAlign="top" align="left" iconType="square" iconSize={10} wrapperStyle={legendStyle} />
                <Bar dataKey="discounted_delivered" name="İndirimli yemek" stackId="c" fill={C.blue} stroke="#fff" strokeWidth={1} maxBarSize={24} isAnimationActive={false} />
                <Bar dataKey="suspended_delivered" name="Askıda öğün" stackId="c" fill={C.orange} stroke="#fff" strokeWidth={1} radius={[0, 4, 4, 0]} maxBarSize={24} isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </ChartCard>

      <Card title="İndirimli yemek, Askıda Öğün ve bağış">
        <div className="grid gap-3 sm:grid-cols-3">
          <Stat label="Öğrenci tasarrufu" value={formatTL(d.student_savings_tl)} hint={`${intFmt.format(d.unique_students)} farklı öğrenci · teslim oranı ${pct(d.pickup_rate)}`} />
          <Stat
            label="Askıda öğün"
            value={`${intFmt.format(s.delivered)} öğün`}
            hint={`${intFmt.format(s.unique_students)} öğrenci · ${s.applications_submitted} başvuru (${s.applications_approved} onay, ${s.applications_rejected} ret, ${s.applications_pending} bekleyen)`}
          />
          <Stat label="Bağışlar" value={formatTL(donations.amount_tl)} hint={`${donations.count} bağış · ${donations.meals} öğün`} />
        </div>
        <p className="mt-3 text-xs text-gray-500">
          Teslim alınmayan: {d.no_shows} (ayrıca {d.no_shows_excused} mazeretli) · İptal: {d.cancelled}. Rapor kişisel veri içermez.
        </p>
      </Card>
    </>
  )
}
