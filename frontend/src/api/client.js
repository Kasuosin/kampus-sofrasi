import axios from 'axios'

/**
 * Tüm API çağrıları bu istemci üzerinden yapılır.
 *
 * Güvenlik:
 * - Access token YALNIZCA bellekte tutulur (localStorage'a yazılmaz → XSS ile kalıcı çalınamaz).
 * - Refresh token httpOnly cookie'dedir; JavaScript onu hiç görmez.
 * - 401 alındığında tek bir yenileme isteği yapılır (aynı anda gelen 401'ler bunu bekler).
 */
const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1',
  timeout: 10000,
  withCredentials: true,
})

let accessToken = null
let refreshPromise = null
let onSessionExpired = () => {}

export function setAccessToken(token) {
  accessToken = token
}

export function setSessionExpiredHandler(handler) {
  onSessionExpired = handler
}

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms))

async function doRefresh() {
  try {
    return (await apiClient.post('/auth/refresh', null, { _skipAuthRefresh: true })).data
  } catch (error) {
    // Başka bir sekme oturumu aynı anda yeniledi: tarayıcıdaki cookie artık güncel → bir kez daha dene
    if (error.response?.data?.code === 'refresh_race') {
      await sleep(300)
      return (await apiClient.post('/auth/refresh', null, { _skipAuthRefresh: true })).data
    }
    throw error
  }
}

/** Cookie'deki refresh token ile yeni access token alır. Aynı anda yalnızca bir istek yapılır. */
export function refreshSession() {
  if (!refreshPromise) {
    refreshPromise = doRefresh()
      .then((data) => {
        accessToken = data.access_token
        return data
      })
      .finally(() => {
        refreshPromise = null
      })
  }
  return refreshPromise
}

apiClient.interceptors.request.use((config) => {
  if (accessToken && !config.headers.Authorization) {
    config.headers.Authorization = `Bearer ${accessToken}`
  }
  return config
})

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config
    const status = error.response?.status
    const isAuthCall = original?.url?.startsWith('/auth/')
    if (status !== 401 || !original || original._retried || original._skipAuthRefresh || isAuthCall) {
      return Promise.reject(error)
    }
    original._retried = true
    try {
      await refreshSession()
      original.headers.Authorization = `Bearer ${accessToken}`
      return apiClient(original)
    } catch {
      accessToken = null
      onSessionExpired()
      return Promise.reject(error)
    }
  },
)

export default apiClient
