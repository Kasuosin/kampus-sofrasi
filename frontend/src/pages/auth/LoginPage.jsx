import { useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'

import { Alert, AuthLayout, Button, Field } from '../../components/ui'
import { useAuth } from '../../context/AuthContext'
import { errorMessage } from '../../utils/errors'
import { homeForRole } from '../../utils/roles'

export default function LoginPage() {
  const { login, status, user } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [username, setUsername] = useState(location.state?.username || '')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  // Yönlendirmeyle gelen başarı mesajı, ilk denemeden sonra gizlenir (hata ile yan yana görünmesin)
  const [showRedirectMessage, setShowRedirectMessage] = useState(true)

  if (status === 'authenticated') return <Navigate to={homeForRole(user.role)} replace />

  async function handleSubmit(e) {
    e.preventDefault()
    setError('')
    setShowRedirectMessage(false)
    setLoading(true)
    try {
      const u = await login(username.trim(), password)
      const from = location.state?.from
      navigate(from && from !== '/giris' ? from : homeForRole(u.role), { replace: true })
    } catch (err) {
      setError(errorMessage(err))
      setPassword('')
    } finally {
      setLoading(false)
    }
  }

  return (
    <AuthLayout
      title="Giriş yap"
      subtitle="Öğrenciler öğrenci numarasıyla, görevliler e-posta adresiyle giriş yapar."
      footer={
        <>
          Hesabınız yok mu?{' '}
          <Link to="/kayit" className="font-semibold text-brand-600 underline">
            Öğrenci kaydı
          </Link>
        </>
      }
    >
      <Alert kind="success">{showRedirectMessage && location.state?.message}</Alert>
      <Alert>{error}</Alert>
      <form onSubmit={handleSubmit} noValidate>
        <Field
          id="username"
          label="Öğrenci numarası veya e-posta"
          autoComplete="username"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          required
        />
        <Field
          id="password"
          label="Parola"
          type="password"
          autoComplete="current-password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
        />
        <Button loading={loading} disabled={!username || !password}>
          Giriş yap
        </Button>
      </form>
      <p className="mt-4 text-center text-sm">
        <Link to="/parola-sifirla" className="text-brand-600 underline">
          Parolamı unuttum
        </Link>
      </p>
    </AuthLayout>
  )
}
