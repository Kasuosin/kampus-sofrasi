/** Yönetim paneli yardımcıları (bileşen olmayan dışa aktarımlar). */
import { useCallback, useState } from 'react'

import { errorMessage } from '../../utils/errors'

/**
 * Veri yükleme durumu (S6): track(promise) yükleniyor/hata durumunu yönetir. Hata olursa Türkçe
 * mesaj saklanır ve undefined döner; çağıran yalnızca başarılı sonucu işler: track(p).then((r) => r && set(r)).
 */
export function useLoadState() {
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const track = useCallback(async (promise) => {
    setLoading(true)
    setError('')
    try {
      return await promise
    } catch (err) {
      setError(errorMessage(err))
      return undefined
    } finally {
      setLoading(false)
    }
  }, [])
  return { loading, error, track }
}

/** İşlem çalıştırıp başarı/hata mesajını yöneten küçük yardımcı. */
export function useAction() {
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState(null)
  const run = useCallback(async (fn, success) => {
    setBusy(true)
    setMessage(null)
    try {
      const result = await fn()
      if (success) setMessage({ kind: 'success', text: success })
      return result
    } catch (err) {
      setMessage({ kind: 'error', text: errorMessage(err) })
      return undefined
    } finally {
      setBusy(false)
    }
  }, [])
  return { busy, message, setMessage, run }
}

export const formatDate = (d) => (d ? new Date(`${d}T12:00:00`).toLocaleDateString('tr-TR') : '—')

export const ACTION_LABELS = {
  LOGIN_SUCCESS: 'Giriş',
  LOGIN_FAILED: 'Hatalı giriş',
  LOGIN_LOCKED: 'Hesap kilitlendi',
  ACCOUNT_ACTIVATED: 'Hesap etkinleştirildi',
  PASSWORD_RESET_REQUESTED: 'Parola sıfırlama istendi',
  PASSWORD_RESET_COMPLETED: 'Parola sıfırlandı',
  RESERVATION_CREATED: 'Rezervasyon',
  RESERVATION_CANCELLED: 'Rezervasyon iptali',
  RESERVATION_EXPIRED: 'Rezervasyon süresi doldu',
  DELIVERY_COMPLETED: 'Teslimat',
  QR_VERIFY_FAILED: 'Geçersiz okutma',
  LISTING_CREATED: 'İlan oluşturuldu',
  LISTING_CLOSED: 'İlan kapatıldı',
  LISTING_PORTIONS_ADDED: 'Porsiyon eklendi',
  CAFETERIA_CREATED: 'Yemekhane eklendi',
  CAFETERIA_UPDATED: 'Yemekhane güncellendi',
  SERVICE_WINDOWS_UPDATED: 'Servis saatleri',
  STAFF_ASSIGNED: 'Görevli atandı',
  STAFF_UNASSIGNED: 'Görevli ataması kaldırıldı',
  STAFF_CREATED: 'Görevli oluşturuldu',
  STAFF_UPDATED: 'Görevli güncellendi',
  USER_SUSPENDED: 'Hesap askıya alındı',
  USER_ACTIVATED: 'Hesap aktifleştirildi',
  SETTINGS_UPDATED: 'Ayarlar değişti',
  REGISTRY_IMPORT: 'Öğrenci listesi içe aktarıldı',
  SPONSOR_CREATED: 'Sponsor eklendi',
  SPONSOR_UPDATED: 'Sponsor güncellendi',
  DONATION_RECORDED: 'Bağış kaydedildi',
  SUPPORT_APPLICATION_SUBMITTED: 'Askıda Öğün başvurusu',
  SUPPORT_APPLICATION_VIEWED: 'Başvuru gerekçesi görüntülendi',
  SUPPORT_APPLICATION_APPROVED: 'Başvuru onaylandı',
  SUPPORT_APPLICATION_REJECTED: 'Başvuru reddedildi',
  SUSPENDED_MEAL_CLAIMED: 'Askıda öğün kodu',
  SUSPENDED_MEAL_CLAIM_CANCELLED: 'Askıda öğün kodu iptali',
  SUSPENDED_MEAL_CLAIM_EXPIRED: 'Askıda öğün kodu süresi doldu',
  VERIFICATION_CODE_SENT: 'Doğrulama kodu gönderildi',
  VERIFICATION_FAILED: 'Hatalı doğrulama kodu',
  REFRESH_TOKEN_REUSE: 'Şüpheli oturum (token tekrar kullanımı)',
  RATE_LIMITED: 'İstek sınırı aşıldı (IP)',
  SUSPICIOUS_QR_SCANNING: 'Şüpheli: çok sayıda geçersiz okutma',
  RESTRICTION_APPLIED: 'No-show kısıtlaması uygulandı',
  RESTRICTION_LIFTED: 'Kısıtlama kaldırıldı',
  NO_SHOW_EXCUSED: 'No-show düzeltildi (mazeretli)',
  SUPPORT_APPLICATIONS_ANONYMIZED: 'Başvuru gerekçeleri anonimleştirildi (KVKK)',
  REPORT_EXPORTED: 'Rapor dışa aktarıldı',
}
