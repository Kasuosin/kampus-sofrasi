import apiClient from './client'

const get = async (url, params) => (await apiClient.get(url, { params })).data
const post = async (url, body) => (await apiClient.post(url, body)).data
const patch = async (url, body) => (await apiClient.patch(url, body)).data
const put = async (url, body) => (await apiClient.put(url, body)).data

// İstatistik
export const getOverview = () => get('/admin/stats/overview')
export const getReport = (params) => get('/admin/reports', params)
/** CSV'yi yetkili istekle indirir (Authorization başlığı gerektiği için düz bağlantı kullanılamaz). */
export async function downloadReportCsv(params) {
  const res = await apiClient.get('/admin/reports.csv', { params, responseType: 'blob' })
  const url = URL.createObjectURL(res.data)
  const a = document.createElement('a')
  a.href = url
  a.download = `rapor_${params.from}_${params.to}.csv`
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}

// No-show ve kısıtlamalar
export const getUserNoShows = (userId) => get(`/admin/users/${userId}/no-shows`)
export const excuseNoShow = (reservationId, note) => post(`/admin/reservations/${reservationId}/excuse`, { note })
export const liftRestriction = (restrictionId, note) => post(`/admin/restrictions/${restrictionId}/lift`, { note })

// Başvurular
export const PAGE_SIZE = 50
export const listApplications = (status, offset = 0) =>
  get('/admin/support-applications', { ...(status ? { status } : {}), limit: PAGE_SIZE, offset })
export const getApplication = (id) => get(`/admin/support-applications/${id}`)
export const approveApplication = (id, body) => post(`/admin/support-applications/${id}/approve`, body)
export const rejectApplication = (id, body) => post(`/admin/support-applications/${id}/reject`, body)

// Havuz
export const getPool = () => get('/admin/suspended-meals/pool')
export const listSponsors = () => get('/admin/sponsors')
export const createSponsor = (body) => post('/admin/sponsors', body)
export const listDonations = (offset = 0) => get('/admin/donations', { limit: PAGE_SIZE, offset })
export const createDonation = (body) => post('/admin/donations', body)

// Yemekhaneler
export const listCafeterias = () => get('/admin/cafeterias')
export const createCafeteria = (body) => post('/admin/cafeterias', body)
export const updateCafeteria = (id, body) => patch(`/admin/cafeterias/${id}`, body)
export const setServiceWindows = (id, windows) =>
  put(`/admin/cafeterias/${id}/service-windows`, { windows })
export const getCafeteriaStaff = (id) => get(`/admin/cafeterias/${id}/staff`)
export const assignStaff = (cafeteriaId, userId) =>
  apiClient.put(`/admin/cafeterias/${cafeteriaId}/staff/${userId}`)
export const unassignStaff = (cafeteriaId, userId) =>
  apiClient.delete(`/admin/cafeterias/${cafeteriaId}/staff/${userId}`)

// Kullanıcılar
export const listUsers = (params) => get('/admin/users', params)
export const createStaff = (body) => post('/admin/staff', body)
export const updateStaff = (id, body) => patch(`/admin/staff/${id}`, body)
export const suspendUser = (id, reason) => post(`/admin/users/${id}/suspend`, { reason })
export const activateUser = (id) => post(`/admin/users/${id}/activate`)
export const getUserAudit = (id) => get(`/admin/users/${id}/audit-logs`)
export const listAuditLogs = (params) => get('/admin/audit-logs', params)

// Ayarlar ve öğrenci listesi
export const getSettings = () => get('/admin/settings')
export const updateSettings = (values) => patch('/admin/settings', { values })
export async function importRegistry(file, { dryRun, deactivateMissing }) {
  const form = new FormData()
  form.append('file', file)
  try {
    return (
      await apiClient.post('/admin/registry/import', form, {
        params: { dry_run: dryRun, deactivate_missing: deactivateMissing },
      })
    ).data
  } catch (err) {
    // 422: dosyada hatalı satırlar var; rapor yine gövdede döner
    if (err.response?.status === 422 && err.response.data?.errors) return err.response.data
    throw err
  }
}
