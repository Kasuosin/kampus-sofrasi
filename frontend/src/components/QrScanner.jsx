import { Html5Qrcode } from 'html5-qrcode'
import { useEffect, useRef, useState } from 'react'

const REGION_ID = 'qr-reader'
const DUPLICATE_MS = 4000 // aynı kod art arda okunursa tekrar gönderilmez

/** Kamera hatalarını görevlinin anlayacağı, ne yapacağını söyleyen mesajlara çevirir. */
function cameraErrorMessage(err) {
  const text = `${err?.name || ''} ${err?.message || err || ''}`
  if (/NotAllowed|Permission|denied/i.test(text)) {
    return 'Kamera izni verilmedi. Adres çubuğundaki kamera simgesinden izin verip "Kamerayı başlat"a tekrar basın ya da kodu aşağıya elle girin.'
  }
  if (/NotFound|not found|no camera|Requested device/i.test(text)) {
    return 'Bu cihazda kamera bulunamadı. Öğrencinin ekranındaki 8 karakterlik kodu aşağıya elle girin.'
  }
  if (/NotReadable|in use|Could not start/i.test(text)) {
    return 'Kamera başka bir uygulama tarafından kullanılıyor. O uygulamayı kapatıp tekrar deneyin ya da kodu elle girin.'
  }
  return 'Kamera başlatılamadı. Kodu aşağıya elle girebilirsiniz.'
}

export default function QrScanner({ onScan, busy }) {
  const [state, setState] = useState('idle') // idle | starting | running
  const [error, setError] = useState('')
  const scannerRef = useRef(null)
  const busyRef = useRef(busy)
  const lastRef = useRef({ code: '', at: 0 })
  const onScanRef = useRef(onScan)

  useEffect(() => {
    busyRef.current = busy
    onScanRef.current = onScan
  }, [busy, onScan])

  async function stop() {
    const s = scannerRef.current
    scannerRef.current = null
    if (s) {
      try {
        if (s.isScanning) await s.stop()
        s.clear()
      } catch {
        /* kamera zaten kapanmış olabilir */
      }
    }
    setState('idle')
  }

  async function start() {
    setError('')
    if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) {
      setError(
        'Kamera yalnızca güvenli bağlantıda (HTTPS veya localhost) kullanılabilir. Kodu elle girin.',
      )
      return
    }
    setState('starting')
    const scanner = new Html5Qrcode(REGION_ID, { verbose: false })
    scannerRef.current = scanner
    try {
      await scanner.start(
        { facingMode: 'environment' },
        { fps: 10, qrbox: { width: 220, height: 220 } },
        (text) => {
          const now = Date.now()
          if (busyRef.current) return
          if (text === lastRef.current.code && now - lastRef.current.at < DUPLICATE_MS) return
          lastRef.current = { code: text, at: now }
          onScanRef.current(text)
        },
        () => {}, // her karede "QR bulunamadı" bildirimi gelir; yok sayılır
      )
      setState('running')
    } catch (err) {
      scannerRef.current = null
      setState('idle')
      setError(cameraErrorMessage(err))
    }
  }

  // Sayfadan çıkınca kamerayı kapat
  useEffect(
    () => () => {
      const s = scannerRef.current
      if (s?.isScanning) s.stop().then(() => s.clear()).catch(() => {})
    },
    [],
  )

  return (
    <div>
      <div
        id={REGION_ID}
        className={`mx-auto w-full max-w-sm overflow-hidden rounded-xl bg-gray-900 ${state === 'idle' ? 'hidden' : ''}`}
        data-testid="qr-reader"
      />
      {state === 'idle' && (
        <div className="mx-auto flex h-48 w-full max-w-sm items-center justify-center rounded-xl border-2 border-dashed border-gray-300 bg-gray-50 text-center text-sm text-gray-500">
          Kamera kapalı
        </div>
      )}
      {error && (
        <p role="alert" className="mx-auto mt-3 max-w-sm rounded-lg bg-amber-50 p-3 text-sm text-amber-900">
          {error}
        </p>
      )}
      <div className="mt-3 flex justify-center">
        {state === 'running' ? (
          <button
            type="button"
            onClick={stop}
            className="rounded-lg border border-gray-300 px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50"
          >
            Kamerayı durdur
          </button>
        ) : (
          <button
            type="button"
            onClick={start}
            disabled={state === 'starting'}
            className="rounded-lg bg-gray-900 px-4 py-2 text-sm font-semibold text-white hover:bg-gray-800 disabled:opacity-60"
          >
            {state === 'starting' ? 'Kamera açılıyor…' : 'Kamerayı başlat'}
          </button>
        )}
      </div>
    </div>
  )
}
