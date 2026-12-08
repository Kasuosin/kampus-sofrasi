import { useCallback, useEffect, useState } from 'react'

import { getSettings, importRegistry, updateSettings } from '../../api/admin'
import { Alert } from '../../components/ui'
import { Btn, Card, LoadState } from './common'
import { useAction, useLoadState } from './helpers'

export default function SettingsTab() {
  const [settings, setSettings] = useState([])
  const [draft, setDraft] = useState({})
  const action = useAction()
  const importAction = useAction()
  const [file, setFile] = useState(null)
  const [dryRun, setDryRun] = useState(true)
  const [deactivate, setDeactivate] = useState(false)
  const [report, setReport] = useState(null)

  const ls = useLoadState()
  const { track } = ls
  const loadSettings = useCallback(() => {
    track(getSettings()).then((s) => {
      if (!s) return
      setSettings(s)
      setDraft(Object.fromEntries(s.map((x) => [x.key, String(x.value)])))
    })
  }, [track])
  useEffect(() => {
    loadSettings()
  }, [loadSettings])

  const changed = settings.filter((s) => draft[s.key] !== String(s.value))

  async function save() {
    const values = Object.fromEntries(
      changed.map((s) => [s.key, s.kind === 'date' ? draft[s.key] : Number(String(draft[s.key]).replace(',', '.'))]),
    )
    const result = await action.run(() => updateSettings(values), 'Ayarlar kaydedildi; yeni değerler hemen geçerli.')
    if (result) {
      setSettings(result)
      setDraft(Object.fromEntries(result.map((x) => [x.key, String(x.value)])))
    }
  }

  return (
    <>
      <Card title="Sistem ayarları">
        <LoadState state={ls} onRetry={loadSettings} />
        {action.message && <Alert kind={action.message.kind}>{action.message.text}</Alert>}
        <div className="grid gap-3 md:grid-cols-2">
          {settings.map((s) => (
            <label key={s.key} className="block text-sm">
              <span className="mb-1 block font-medium text-gray-800">{s.label}</span>
              <input
                type={s.kind === 'date' ? 'date' : 'number'}
                step={s.kind === 'float' ? '0.05' : '1'}
                min={s.minimum ?? undefined}
                max={s.maximum ?? undefined}
                value={draft[s.key] ?? ''}
                onChange={(e) => setDraft({ ...draft, [s.key]: e.target.value })}
                className={`w-full rounded-lg border px-3 py-2 ${draft[s.key] !== String(s.value) ? 'border-amber-500 bg-amber-50' : 'border-gray-300'}`}
              />
              {s.kind !== 'date' && <span className="mt-0.5 block text-xs text-gray-500">{s.minimum}–{s.maximum}</span>}
            </label>
          ))}
        </div>
        <div className="mt-4">
          <Btn disabled={!changed.length || action.busy} onClick={save}>
            {changed.length ? `${changed.length} değişikliği kaydet` : 'Değişiklik yok'}
          </Btn>
        </div>
      </Card>

      <Card title="Öğrenci listesi (CSV) içe aktarma">
        <p className="mb-3 text-sm text-gray-600">
          Başlıklar: <code>student_no, full_name, email</code> [, <code>is_active</code>]. Ayırıcı virgül
          veya noktalı virgül, kodlama UTF-8. Tek bir hatalı satır varsa hiçbir kayıt yazılmaz.
        </p>
        {importAction.message && <Alert kind={importAction.message.kind}>{importAction.message.text}</Alert>}
        <div className="flex flex-wrap items-center gap-4">
          <input aria-label="CSV dosyası" type="file" accept=".csv,text/csv" onChange={(e) => setFile(e.target.files?.[0] || null)} className="text-sm" />
          <label className="inline-flex items-center gap-1 text-sm">
            <input type="checkbox" checked={dryRun} onChange={(e) => setDryRun(e.target.checked)} /> Yalnızca doğrula (kaydetme)
          </label>
          <label className="inline-flex items-center gap-1 text-sm">
            <input type="checkbox" checked={deactivate} onChange={(e) => setDeactivate(e.target.checked)} /> Dosyada olmayanları pasifleştir
          </label>
          <Btn
            disabled={!file || importAction.busy}
            onClick={async () => {
              const r = await importAction.run(() => importRegistry(file, { dryRun, deactivateMissing: deactivate }))
              if (r) setReport(r)
            }}
          >
            {dryRun ? 'Doğrula' : 'İçe aktar'}
          </Btn>
        </div>
        {report && (
          <div className="mt-4 rounded-xl bg-gray-50 p-4 text-sm" data-testid="import-report">
            <p className="font-semibold">
              {report.error_count ? `${report.error_count} hatalı satır — hiçbir kayıt yazılmadı` : report.dry_run ? 'Doğrulama başarılı (kaydedilmedi)' : 'İçe aktarıldı'}
            </p>
            <p className="text-gray-700">
              {report.total_rows} satır · yeni {report.created} · güncellenen {report.updated} · değişmeyen {report.unchanged} · pasifleştirilen {report.deactivated}
            </p>
            {report.errors.length > 0 && (
              <ul className="mt-2 list-inside list-disc text-red-800">
                {report.errors.map((e) => (
                  <li key={`${e.line}-${e.error}`}>Satır {e.line}: {e.error}</li>
                ))}
              </ul>
            )}
          </div>
        )}
      </Card>
    </>
  )
}
