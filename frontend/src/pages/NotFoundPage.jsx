import { Link } from 'react-router-dom'

export default function NotFoundPage() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-4 p-6">
      <h1 className="text-2xl font-bold text-gray-900">Sayfa bulunamadı</h1>
      <Link to="/" className="text-brand-600 underline">
        Ana sayfaya dön
      </Link>
    </main>
  )
}
