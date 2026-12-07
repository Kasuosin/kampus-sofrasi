export default function Spinner({ fullScreen = false }) {
  const spinner = (
    <div
      role="status"
      aria-label="Yükleniyor"
      className="h-8 w-8 animate-spin rounded-full border-4 border-brand-100 border-t-brand-600"
    />
  )
  if (!fullScreen) return spinner
  return <div className="flex min-h-screen items-center justify-center">{spinner}</div>
}
