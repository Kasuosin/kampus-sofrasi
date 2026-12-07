/** API hatasından kullanıcıya gösterilecek Türkçe mesajı çıkarır. */
export function errorMessage(error, fallback = 'Bir hata oluştu. Lütfen tekrar deneyin.') {
  if (!error?.response) {
    return 'Sunucuya ulaşılamıyor. İnternet bağlantınızı kontrol edin.'
  }
  const detail = error.response.data?.detail
  return typeof detail === 'string' ? detail : fallback
}

export function errorCode(error) {
  return error?.response?.data?.code
}
