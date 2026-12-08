/** Küçük, tekrar kullanılabilir form ve düzen bileşenleri. */

export function AuthLayout({ title, subtitle, children, footer }) {
  return (
    <main className="flex min-h-screen items-center justify-center bg-gray-50 p-4">
      <div className="w-full max-w-sm">
        <div className="mb-6 text-center">
          <img src="/deu-logo.png" alt="Dokuz Eylül Üniversitesi logosu" className="mx-auto mb-3 h-20 w-auto" />
          <p className="text-xs font-semibold uppercase tracking-wide text-brand-600">
            Dokuz Eylül Üniversitesi
          </p>
          <h1 className="mt-1 text-lg font-bold text-gray-900">Kampüs Sofrası</h1>
        </div>
        <section className="rounded-2xl border border-gray-200 bg-white p-6 shadow-sm">
          <h2 className="text-xl font-semibold text-gray-900">{title}</h2>
          {subtitle && <p className="mt-1 text-sm text-gray-600">{subtitle}</p>}
          <div className="mt-6">{children}</div>
        </section>
        {footer && <div className="mt-4 text-center text-sm text-gray-600">{footer}</div>}
      </div>
    </main>
  )
}

export function Field({ label, id, hint, error, ...inputProps }) {
  const describedBy = [hint && `${id}-hint`, error && `${id}-error`].filter(Boolean).join(' ')
  return (
    <div className="mb-4">
      <label htmlFor={id} className="mb-1 block text-sm font-medium text-gray-800">
        {label}
      </label>
      <input
        id={id}
        aria-invalid={Boolean(error)}
        aria-describedby={describedBy || undefined}
        className={`w-full rounded-lg border px-3 py-2 text-base outline-none focus:ring-2 focus:ring-brand-500 ${
          error ? 'border-red-400' : 'border-gray-300'
        }`}
        {...inputProps}
      />
      {hint && !error && (
        <p id={`${id}-hint`} className="mt-1 text-xs text-gray-500">
          {hint}
        </p>
      )}
      {error && (
        <p id={`${id}-error`} className="mt-1 text-xs text-red-600">
          {error}
        </p>
      )}
    </div>
  )
}

export function Button({ children, loading = false, variant = 'primary', ...props }) {
  const styles = {
    primary: 'bg-brand-600 text-white hover:bg-brand-700 disabled:bg-brand-500/60',
    secondary: 'border border-gray-300 bg-white text-gray-800 hover:bg-gray-50 disabled:opacity-60',
  }
  return (
    <button
      type="submit"
      disabled={loading || props.disabled}
      className={`w-full rounded-lg px-4 py-2.5 font-semibold transition ${styles[variant]}`}
      {...props}
    >
      {loading ? 'Lütfen bekleyin…' : children}
    </button>
  )
}

export function Alert({ kind = 'error', children }) {
  if (!children) return null
  const styles = {
    error: 'border-red-200 bg-red-50 text-red-800',
    success: 'border-brand-100 bg-brand-50 text-brand-700',
    info: 'border-blue-200 bg-blue-50 text-blue-800',
  }
  return (
    <div role={kind === 'error' ? 'alert' : 'status'} className={`mb-4 rounded-lg border p-3 text-sm ${styles[kind]}`}>
      {children}
    </div>
  )
}
