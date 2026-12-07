import { useEffect, useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'

import { requestRegistration, verifyEmail } from '../../api/auth'
import { Alert, AuthLayout, Button, Field } from '../../components/ui'
import { errorCode, errorMessage } from '../../utils/errors'

const RESEND_SECONDS = 60
const MIN_PASSWORD = 10

/** 2. adım: e-posta kodu + parola belirleme → hesap etkinleşir. */
export default function VerifyEmailPage() {
  const location = useLocation()
  const navigate = useNavigate()
  const studentNo = location.state?.studentNo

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

  if (!studentNo) return <Navigate to="/kayit" replace />

  const errors = {
    code: /^\d{6}$/.test(code) ? '' : 'Kod 6 haneli olmalıdır.',
    password:
      password.length < MIN_PASSWORD
        ? `Parola en az ${MIN_PASSWORD} karakter olmalıdır.`
        : password.includes(studentNo)
          ? 'Parola öğrenci numaranızı içermemelidir.'
          : '',
    password2: password2 === password ? '' : 'Parolalar eşleşmiyor.',
  }
  const hasErrors = Object.values(errors).some(Boolean)

  async function handleSubmit(e) {
    e.preventDefault()
    setSubmitted(true)
    if (hasErrors) return
    setError('')
    setLoading(true)
    try {
      await verifyEmail({ studentNo, code, password })
      navigate('/giris', {
        replace: true,
        state: { username: studentNo, message: 'Hesabınız etkinleştirildi. Giriş yapabilirsiniz.' },
      })
    } catch (err) {
      setError(errorMessage(err))
      if (errorCode(err) === 'too_many_attempts') setCode('')
    } finally {
      setLoading(false)
    }
  }

  async function handleResend() {
    setError('')
    setCooldown(RESEND_SECONDS)
    try {
      const { message } = await requestRegistration(studentNo)
      setInfo(message)
    } catch (err) {
      setError(errorMessage(err))
    }
  }

  return (
    <AuthLayout
      title="E-postanı doğrula"
      subtitle={`${studentNo} numarası için üniversite e-postana gönderilen kodu gir ve parolanı belirle.`}
      footer={
        <Link to="/kayit" className="text-brand-600 underline">
          Farklı bir numarayla kayıt ol
        </Link>
      }
    >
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
          label="Parola"
          type="password"
          autoComplete="new-password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          error={submitted ? errors.password : ''}
          hint={`En az ${MIN_PASSWORD} karakter. Uzun bir parola cümlesi kullanabilirsiniz.`}
        />
        <Field
          id="password2"
          label="Parola (tekrar)"
          type="password"
          autoComplete="new-password"
          value={password2}
          onChange={(e) => setPassword2(e.target.value)}
          error={submitted ? errors.password2 : ''}
        />
        <Button loading={loading}>Hesabımı etkinleştir</Button>
      </form>
      <button
        type="button"
        onClick={handleResend}
        disabled={cooldown > 0}
        className="mt-4 w-full text-sm text-brand-600 underline disabled:text-gray-400 disabled:no-underline"
      >
        {cooldown > 0 ? `Kodu tekrar gönder (${cooldown} sn)` : 'Kodu tekrar gönder'}
      </button>
    </AuthLayout>
  )
}
