/** Yönetim paneli için küçük, ortak bileşenler. (Bileşen olmayanlar: helpers.js) */

export function Card({ title, children, actions }) {
  return (
    <section className="mb-6 rounded-2xl border border-gray-200 bg-white p-5 shadow-sm">
      {(title || actions) && (
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          {title && <h2 className="text-lg font-semibold text-gray-900">{title}</h2>}
          {actions}
        </div>
      )}
      {children}
    </section>
  )
}

export function Table({ head, children, empty = 'Kayıt yok.' }) {
  const rows = Array.isArray(children) ? children.filter(Boolean) : children
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead>
          <tr className="border-b border-gray-200 text-xs uppercase tracking-wide text-gray-500">
            {head.map((h) => (
              <th key={h} className="whitespace-nowrap px-2 py-2 font-semibold">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-100">
          {Array.isArray(rows) && rows.length === 0 ? (
            <tr>
              <td colSpan={head.length} className="px-2 py-4 text-center text-gray-500">
                {empty}
              </td>
            </tr>
          ) : (
            rows
          )}
        </tbody>
      </table>
    </div>
  )
}

export const Td = ({ children, className = '' }) => <td className={`px-2 py-2 align-top ${className}`}>{children}</td>

export function Btn({ children, variant = 'primary', className = '', ...props }) {
  const styles = {
    primary: 'bg-brand-600 text-white hover:bg-brand-700',
    secondary: 'border border-gray-300 bg-white text-gray-800 hover:bg-gray-50',
    danger: 'bg-red-600 text-white hover:bg-red-700',
  }
  return (
    <button
      type="button"
      className={`whitespace-nowrap rounded-lg px-3 py-1.5 text-sm font-semibold disabled:opacity-50 ${styles[variant]} ${className}`}
      {...props}
    >
      {children}
    </button>
  )
}

export function Input({ label, id, className = '', ...props }) {
  return (
    <label htmlFor={id} className={`block text-sm ${className}`}>
      <span className="mb-1 block font-medium text-gray-800">{label}</span>
      <input id={id} className="w-full rounded-lg border border-gray-300 px-3 py-2" {...props} />
    </label>
  )
}

export function Stat({ label, value, hint }) {
  return (
    <div className="rounded-xl border border-gray-200 bg-white p-4">
      <p className="text-xs font-medium uppercase tracking-wide text-gray-500">{label}</p>
      <p className="mt-1 text-2xl font-bold text-gray-900">{value}</p>
      {hint && <p className="mt-0.5 text-xs text-gray-500">{hint}</p>}
    </div>
  )
}

/** Sayfalama: önceki/sonraki ve gösterilen aralık. Tek sayfalık listede görünmez. */
export function Pager({ offset, pageSize, count, onChange }) {
  if (offset === 0 && count < pageSize) return null
  return (
    <div className="mt-3 flex items-center justify-between gap-2 text-sm text-gray-600">
      <Btn variant="secondary" disabled={offset === 0} onClick={() => onChange(Math.max(0, offset - pageSize))}>
        Önceki
      </Btn>
      <span>
        {count === 0 ? 'Kayıt yok' : `${offset + 1}–${offset + count}. kayıtlar`}
      </span>
      <Btn variant="secondary" disabled={count < pageSize} onClick={() => onChange(offset + pageSize)}>
        Sonraki
      </Btn>
    </div>
  )
}

/** Standart yüklenme ve hata gösterimi (S6). Hata varsa "Tekrar dene" düğmesi sunar. */
export function LoadState({ state, onRetry }) {
  if (state.error) {
    return (
      <div role="alert" className="mb-3 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-800">
        <span>{state.error}</span>
        {onRetry && (
          <Btn variant="secondary" onClick={onRetry}>
            Tekrar dene
          </Btn>
        )}
      </div>
    )
  }
  if (state.loading) return <p className="mb-3 text-sm text-gray-500" role="status">Yükleniyor…</p>
  return null
}
