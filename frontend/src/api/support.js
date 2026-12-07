import apiClient from './client'

// --- Öğrenci: Askıda Öğün ---
export const getSupportMe = async () => (await apiClient.get('/support/me')).data
export const applyForSupport = async (statement) =>
  (await apiClient.post('/support/applications', { statement: statement || null })).data
export const getSupportCafeterias = async () => (await apiClient.get('/support/cafeterias')).data
export const createClaim = async (cafeteriaId) =>
  (await apiClient.post('/support/claims', { cafeteria_id: cafeteriaId })).data
export const getClaimQr = async (id) => (await apiClient.get(`/support/claims/${id}/qr`)).data
export const cancelClaim = async (id) => apiClient.post(`/support/claims/${id}/cancel`)
