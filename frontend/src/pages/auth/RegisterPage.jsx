import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import { requestRegistration } from '../../api/auth'
import { Alert, AuthLayout, Button, Field } from '../../components/ui'
import { errorMessage } from '../../utils/errors'

const STUDENT_NO_RE = /^\d{5,15}$/

/** 1. adım: öğrenci numarası → üniversite e-postasına doğrulama kodu. */
export default function RegisterPage() {
  const navigate = useNavigate()
  const [studentNo, setStudentNo] = useState('')
  const [touched, setTouched] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const value = studentNo.trim()
  const invalid = touched && !STUDENT_NO_RE.test(value)

  async function handleSubmit(e) {
    e.preventDefault()
    setTouched(true)
    if (!STUDENT_NO_RE.test(value)) return
    setError('')
    setLoading(true)
    try {
      const { message } = await requestRegistration(value)
      navigate('/dogrula', { state: { studentNo: value, message } })
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  return (
    <AuthLayout
      title="Öğrenci kaydı"
      subtitle="Yalnızca üniversite listesinde kayıtlı DEÜ öğrencileri hesap oluşturabilir."
      footer={
        <>
          Zaten hesabınız var mı?{' '}
          <Link to="/giris" className="font-semibold text-brand-600 underline">
            Giriş yap
          </Link>
        </>
      }
    >
      <Alert>{error}</Alert>
      <form onSubmit={handleSubmit} noValidate>
        <Field
          id="student_no"
          label="Öğrenci numarası"
          inputMode="numeric"
          autoComplete="username"
          value={studentNo}
          onChange={(e) => setStudentNo(e.target.value)}
          onBlur={() => setTouched(true)}
          hint="Doğrulama kodu, numaranıza kayıtlı @ogr.deu.edu.tr adresine gönderilir."
          error={invalid ? 'Öğrenci numarası yalnızca rakamlardan oluşmalıdır (5-15 hane).' : ''}
          required
        />
        <Button loading={loading}>Doğrulama kodu gönder</Button>
      </form>
      {/* Onaylı KVKK aydınlatma metni üniversitenin hukuk birimi onayından sonra buraya eklenecek */}
      <p className="mt-4 text-xs leading-relaxed text-gray-500">
        <strong className="font-semibold text-gray-600">Kişisel verileriniz:</strong> Öğrenci numaranız, adınız ve
        üniversite e-postanız yalnızca öğrenci doğrulaması, rezervasyon ve teslimat için işlenir; başka kullanıcılarla
        paylaşılmaz. KVKK aydınlatma metni, üniversitenin hukuk birimi onayladıktan sonra burada yayımlanacaktır.
      </p>
    </AuthLayout>
  )
}
