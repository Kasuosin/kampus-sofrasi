const STYLES = {
  loading: 'bg-gray-100 text-gray-700',
  ok: 'bg-brand-100 text-brand-700',
  error: 'bg-red-100 text-red-700',
}

const LABELS = { loading: 'Kontrol ediliyor…', ok: 'Çalışıyor', error: 'Erişilemiyor' }

export default function StatusBadge({ state }) {
  return (
    <span className={`rounded-full px-3 py-1 text-sm font-medium ${STYLES[state]}`}>
      {LABELS[state]}
    </span>
  )
}
