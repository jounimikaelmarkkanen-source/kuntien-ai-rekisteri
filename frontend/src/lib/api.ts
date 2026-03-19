const API_BASE = ''

function getToken(): string | null {
  return localStorage.getItem('air_token')
}

export async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const token = getToken()
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  }
  const res = await fetch(`${API_BASE}${path}`, { ...options, headers })
  if (res.status === 401) {
    localStorage.removeItem('air_token')
    window.location.href = '/login'
    throw new Error('Unauthorized')
  }
  if (!res.ok) throw new Error(await res.text())
  return res.json() as Promise<T>
}

// Auth
export const authApi = {
  login: (username: string, password: string) =>
    apiFetch<{ access_token: string; token_type: string }>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    }),
  me: () => apiFetch<{ username: string; role: string; email: string }>('/api/auth/me'),
}

// Dashboard
export const dashboardApi = {
  stats: () => apiFetch<{
    total_systems: number
    by_risk_level: Record<string, number>
    by_status: Record<string, number>
    fria_total: number
    fria_completed: number
    upcoming_milestones: Array<{ date: string; title: string; articles: string[] }>
    transparency_avg: number
    high_risk_without_fria: number
  }>('/api/dashboard'),
}

// AI Systems
export const systemsApi = {
  list: (params?: Record<string, string>) => {
    const q = params ? '?' + new URLSearchParams(params).toString() : ''
    return apiFetch<import('@/types').AiSystem[]>(`/api/systems${q}`)
  },
  get: (id: string) => apiFetch<import('@/types').AiSystem>(`/api/systems/${id}`),
  create: (data: Partial<import('@/types').AiSystem>) =>
    apiFetch<import('@/types').AiSystem>('/api/systems', { method: 'POST', body: JSON.stringify(data) }),
  update: (id: string, data: Partial<import('@/types').AiSystem>) =>
    apiFetch<import('@/types').AiSystem>(`/api/systems/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  delete: (id: string) =>
    apiFetch<void>(`/api/systems/${id}`, { method: 'DELETE' }),
}

// FRIA
export const friaApi = {
  list: () => apiFetch<import('@/types').FriaAssessment[]>('/api/fria'),
  get: (id: string) => apiFetch<import('@/types').FriaAssessment>(`/api/fria/${id}`),
  create: (data: Partial<import('@/types').FriaAssessment>) =>
    apiFetch<import('@/types').FriaAssessment>('/api/fria', { method: 'POST', body: JSON.stringify(data) }),
  update: (id: string, data: Partial<import('@/types').FriaAssessment>) =>
    apiFetch<import('@/types').FriaAssessment>(`/api/fria/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
}

// Risk classifier
export const riskApi = {
  classify: (description: string) =>
    apiFetch<import('@/types').RiskClassification>('/api/risk/classify', {
      method: 'POST',
      body: JSON.stringify({ description }),
    }),
}

// Calendar
export const calendarApi = {
  milestones: () => apiFetch<import('@/types').CalendarMilestone[]>('/api/calendar/milestones'),
  reminders: () => apiFetch<import('@/types').CalendarReminder[]>('/api/calendar/reminders'),
  createReminder: (data: Partial<import('@/types').CalendarReminder>) =>
    apiFetch<import('@/types').CalendarReminder>('/api/calendar/reminders', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  updateReminder: (id: string, data: Partial<import('@/types').CalendarReminder>) =>
    apiFetch<import('@/types').CalendarReminder>(`/api/calendar/reminders/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  deleteReminder: (id: string) =>
    apiFetch<void>(`/api/calendar/reminders/${id}`, { method: 'DELETE' }),
}

// Public register (no auth)
export const publicApi = {
  list: async () => {
    const items = await (fetch('/api/public/register').then((r) => r.json()) as Promise<import('@/types').AiSystem[]>)
    return { items, org_name: 'Kuntaorganisaatio' }
  },
  get: (id: string) =>
    fetch(`/api/public/register/${id}`).then((r) => r.json()) as Promise<import('@/types').AiSystem>,
}

// Yleinen api-apuri PreScreen ja muille sivuille
export const api = {
  post: <T>(path: string, body: unknown): Promise<{ data: T }> =>
    apiFetch<T>(path, { method: 'POST', body: JSON.stringify(body) }).then((data) => ({ data })),
  get: <T>(path: string): Promise<{ data: T }> =>
    apiFetch<T>(path).then((data) => ({ data })),
}

// Settings
export const settingsApi = {
  get: () => apiFetch<import('@/types').OrgSettings>('/api/settings'),
  update: (data: Partial<import('@/types').OrgSettings>) =>
    apiFetch<import('@/types').OrgSettings>('/api/settings', { method: 'PUT', body: JSON.stringify(data) }),
  users: () => apiFetch<import('@/types').User[]>('/api/settings/users'),
  createUser: (data: { username: string; password: string; email: string; role: string }) =>
    apiFetch<import('@/types').User>('/api/settings/users', { method: 'POST', body: JSON.stringify(data) }),
  deleteUser: (username: string) =>
    apiFetch<void>(`/api/settings/users/${username}`, { method: 'DELETE' }),
}

// Liitetiedostot
export const attachmentsApi = {
  list: (entityType: string, entityId: string) =>
    apiFetch<import('@/types').Attachment[]>(
      `/api/attachments?entity_type=${entityType}&entity_id=${entityId}`
    ),
  upload: async (entityType: string, entityId: string, file: File): Promise<import('@/types').Attachment> => {
    const formData = new FormData()
    formData.append('entity_type', entityType)
    formData.append('entity_id', entityId)
    formData.append('file', file)
    const token = localStorage.getItem('air_token')
    const res = await fetch('/api/attachments', {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: formData,
    })
    if (res.status === 401) {
      localStorage.removeItem('air_token')
      window.location.href = '/login'
      throw new Error('Unauthorized')
    }
    if (!res.ok) throw new Error(await res.text())
    return res.json()
  },
  delete: (id: string) => apiFetch<void>(`/api/attachments/${id}`, { method: 'DELETE' }),
}

// Sähköposti-ilmoitukset
export const notificationsApi = {
  emailStatus: () => apiFetch<import('@/types').EmailStatus>('/api/notifications/email-status'),
  checkDeadlines: () =>
    apiFetch<{ sent: number; message: string }>('/api/notifications/check-deadlines', {
      method: 'POST',
    }),
  testEmail: () =>
    apiFetch<{ message: string }>('/api/notifications/test-email', { method: 'POST' }),
  recent: () => apiFetch<import('@/types').EmailNotification[]>('/api/notifications/recent'),
}
