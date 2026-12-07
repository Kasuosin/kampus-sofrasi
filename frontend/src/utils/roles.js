export const ROLE_HOME = {
  student: '/ogrenci',
  staff: '/gorevli',
  admin: '/yonetici',
}

export const ROLE_LABEL = {
  student: 'Öğrenci',
  staff: 'Yemekhane Görevlisi',
  admin: 'Yönetici',
}

export function homeForRole(role) {
  return ROLE_HOME[role] || '/giris'
}
