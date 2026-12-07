import apiClient from './client'

// --- Öğrenci ---
export const getListings = async () => (await apiClient.get('/listings')).data
export const getMyReservations = async () => (await apiClient.get('/reservations/me')).data
export const createReservation = async (listingId) =>
  (await apiClient.post('/reservations', { listing_id: listingId })).data
export const cancelReservation = async (id) =>
  (await apiClient.post(`/reservations/${id}/cancel`)).data

export const getReservationQr = async (id) => (await apiClient.get(`/reservations/${id}/qr`)).data

// --- Görevli: teslimat ---
export const verifyDelivery = async (cafeteriaId, code) =>
  (await apiClient.post('/staff/deliveries/verify', { cafeteria_id: cafeteriaId, code })).data
export const getDeliveries = async (cafeteriaId) =>
  (await apiClient.get('/staff/deliveries', { params: { cafeteria_id: cafeteriaId } })).data

// --- Görevli ---
export const getStaffContext = async () => (await apiClient.get('/staff/context')).data
export const getStaffListings = async () => (await apiClient.get('/staff/listings')).data
export const createListing = async (body) => (await apiClient.post('/staff/listings', body)).data
export const addPortions = async (id, count) =>
  (await apiClient.post(`/staff/listings/${id}/add-portions`, { count })).data
export const closeListing = async (id) => (await apiClient.post(`/staff/listings/${id}/close`)).data
