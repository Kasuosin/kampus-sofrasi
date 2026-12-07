import { useEffect, useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'

import { confirmPasswordReset, requestPasswordReset } from '../../api/auth'
import { Alert, AuthLayout, Button, Field } from '../../components/ui'
import { errorCode, errorMessage } from '../../utils/errors'

const RESEND_SECONDS = 60
const MIN_PASSWORD = 10

/** 1. adım: öğrenci numarası veya e-posta → kayıtlı e-postaya kod. */
export function PasswordResetRequestPage() {
  const navigate = useNavigate()
  const [username, setUsername] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function handleSubmit(e) {
    e.preventDefault()
    if (!username.trim()) return
    setError('')
    setLoading(true)
    try {
      const { message } = await requestPasswordReset(username.trim())
      navigate('/parola-sifirla/dogrula', { state: { username: username.trim(), message } })
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  return (
    <AuthLayout
      title="Parolamı unuttum"
      subtitle="Öğrenciler öğrenci numarasını, görevliler e-posta adresini girer. Kod kayıtlı e-postanıza gönderilir."
      footer={
        <Link to="/giris" className="text-brand-600 underline">
          Giriş sayfasına dön
        </Link>
      }
    >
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
        <Button loading={loading} disabled={!username.trim()}>
          Sıfırlama kodu gönder
        </Button>
      </form>
    </AuthLayout>
  )
}

/** 2. adım: kod + yeni parola → tüm oturumlar kapanır. */
export function PasswordResetConfirmPage() {
  const location = useLocation()
  const navigate = useNavigate()
  const username = location.state?.username
  const [code, setCode] = useState('')
  const [password, setPassword] = useState('')
  const [password2, setPassword2] = useState('')
  const [submitted, setSubmitted] = useState(false)
  const [error, setError] = useState('')
  const [info, setInfo] = useState(location.state?.message || '')
  const [loading, setLoading] = useState(false)
  const [cooldown, setCooldown] = useState(RESEND_SECONDS)

  useEffect(() => {
    if (cooldown <= 0) return undefined
    const t = setTimeout(() => setCooldown((c) => c - 1), 1000)
    return () => clearTimeout(t)
  }, [cooldown])

  if (!username) return <Navigate to="/parola-sifirla" replace />

  const errors = {
    code: /^\d{6}$/.test(code) ? '' : 'Kod 6 haneli olmalıdır.',
    password: password.length < MIN_PASSWORD ? `Parola en az ${MIN_PASSWORD} karakter olmalıdır.` : '',
    password2: password2 === password ? '' : 'Parolalar eşleşmiyor.',
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setSubmitted(true)
    if (Object.values(errors).some(Boolean)) return
    setError('')
    setLoading(true)
    try {
      const { message } = await confirmPasswordReset({ username, code, newPassword: password })
      navigate('/giris', { replace: true, state: { username, message } })
    } catch (err) {
      setError(errorMessage(err))
      if (errorCode(err) === 'too_many_attempts') setCode('')
    } finally {
      setLoading(false)
    }
  }

  async function handleResend() {
    setCooldown(RESEND_SECONDS)
    setError('')
    try {
      setInfo((await requestPasswordReset(username)).message)
    } catch (err) {
      setError(errorMessage(err))
    }
  }

  return (
    <AuthLayout title="Yeni parola belirle" subtitle={`${username} hesabı için e-postanıza gelen kodu girin.`}>
      <Alert kind="info">{info}</Alert>
      <Alert>{error}</Alert>
      <form onSubmit={handleSubmit} noValidate>
        <Field
          id="code"
          label="Doğrulama kodu"
          inputMode="numeric"
          autoComplete="one-time-code"
          maxLength={6}
          value={code}
          onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))}
          error={submitted ? errors.code : ''}
          hint="Kod 10 dakika geçerlidir."
        />
        <Field
          id="password"
          label="Yeni parola"
          type="password"
          autoComplete="new-password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          error={submitted ? errors.password : ''}
          hint={`En az ${MIN_PASSWORD} karakter.`}
        />
        <Field
          id="password2"
          label="Yeni parola (tekrar)"
          type="password"
          autoComplete="new-password"
          value={password2}
          onChange={(e) => setPassword2(e.target.value)}
          error={submitted ? errors.password2 : ''}
        />
        <Button loading={loading}>Parolamı değiştir</Button>
      </form>
      <p className="mt-3 text-xs text-gray-500">
        Parolanız değişince tüm cihazlardaki oturumlarınız kapatılır.
      </p>
      <button
        type="button"
        onClick={handleResend}
        disabled={cooldown > 0}
        className="mt-3 w-full text-sm text-brand-600 underline disabled:text-gray-400 disabled:no-underline"
      >
        {cooldown > 0 ? `Kodu tekrar gönder (${cooldown} sn)` : 'Kodu tekrar gönder'}
      </button>
    </AuthLayout>
  )
}
