import axios from 'axios'

/**
 * Tüm API çağrıları bu istemci üzerinden yapılır.
 * S1'de: access token ekleme ve 401'de refresh token ile yenileme interceptor'ları eklenecek.
 */
const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1',
  timeout: 10000,
  withCredentials: true, // refresh token httpOnly cookie ile taşınacak
})

export default apiClient
