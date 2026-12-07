import apiClient from './client'

export async function requestRegistration(studentNo) {
  const { data } = await apiClient.post('/auth/register', { student_no: studentNo })
  return data
}

export async function verifyEmail({ studentNo, code, password }) {
  const { data } = await apiClient.post('/auth/verify-email', {
    student_no: studentNo,
    code,
    password,
  })
  return data
}

export async function loginRequest(username, password) {
  const { data } = await apiClient.post('/auth/login', { username, password })
  return data
}

export async function logoutRequest() {
  await apiClient.post('/auth/logout')
}

export async function fetchMe() {
  const { data } = await apiClient.get('/auth/me')
  return data
}
