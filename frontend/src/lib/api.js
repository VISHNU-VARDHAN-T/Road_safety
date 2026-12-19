const API_BASE = (import.meta.env.VITE_API_BASE_URL || '/api/v1').replace(/\/$/, '')

const TOKEN_KEY = 'resqcorridor_access_token'
const USER_KEY = 'resqcorridor_user'

export function getStoredToken() {
  return localStorage.getItem(TOKEN_KEY)
}

export function getStoredUser() {
  try {
    const raw = localStorage.getItem(USER_KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

export function saveAuthSession(token, user) {
  localStorage.setItem(TOKEN_KEY, token)
  localStorage.setItem(USER_KEY, JSON.stringify(user))
}

export function clearAuthSession() {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
}

export async function apiRequest(path, options = {}) {
  const token = getStoredToken()
  const headers = {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  })

  if (!response.ok) {
    let errorMessage = `Request failed (${response.status})`
    const rawText = await response.text()
    if (rawText) {
      try {
        const parsed = JSON.parse(rawText)
        if (typeof parsed.detail === 'string') {
          errorMessage = parsed.detail
        } else if (Array.isArray(parsed.detail)) {
          errorMessage = parsed.detail.map((d) => d.msg || JSON.stringify(d)).join('; ')
        } else {
          errorMessage = rawText
        }
      } catch {
        errorMessage = rawText
      }
    }
    const err = new Error(errorMessage)
    err.status = response.status
    throw err
  }

  if (response.status === 204) return null
  return response.json()
}

export const api = {
  health: () => apiRequest('/health'),
  login: (username, password) =>
    apiRequest('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    }),
  me: () => apiRequest('/auth/me'),
  getMetrics: () => apiRequest('/metrics'),

  listIncidents: ({ status, search, activeOnly } = {}) => {
    const params = new URLSearchParams()
    if (status && status !== 'All') params.set('status', status)
    if (search) params.set('search', search)
    if (activeOnly) params.set('active_only', 'true')
    const qs = params.toString()
    return apiRequest(`/incidents${qs ? `?${qs}` : ''}`)
  },
  createIncident: (payload) =>
    apiRequest('/incidents', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getIncident: (incidentId) => apiRequest(`/incidents/${incidentId}`),
  updateIncidentStatus: (incidentId, status) =>
    apiRequest(`/incidents/${incidentId}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    }),

  getAmbulanceRecommendations: (incidentId) =>
    apiRequest(`/incidents/${incidentId}/ambulance-recommendations`, {
      method: 'POST',
    }),
  assignAmbulance: (incidentId, payload) =>
    apiRequest(`/incidents/${incidentId}/assign-ambulance`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  getHospitalRecommendations: (incidentId) =>
    apiRequest(`/incidents/${incidentId}/hospital-recommendations`, {
      method: 'POST',
    }),
  assignHospital: (incidentId, hospitalId) =>
    apiRequest(`/incidents/${incidentId}/assign-hospital`, {
      method: 'POST',
      body: JSON.stringify({ hospital_id: hospitalId }),
    }),

  listAmbulances: () => apiRequest('/ambulances'),
  getAmbulance: (ambulanceId) => apiRequest(`/ambulances/${ambulanceId}`),
  updateAmbulanceStatus: (ambulanceId, status, hospitalId = null) =>
    apiRequest(`/ambulances/${ambulanceId}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status, ...(hospitalId ? { hospital_id: hospitalId } : {}) }),
    }),
  updateAmbulanceLocation: (ambulanceId, location) =>
    apiRequest(`/ambulances/${encodeURIComponent(ambulanceId)}/location`, {
      method: 'POST', body: JSON.stringify(location),
    }),
  getActiveAmbulanceAssignment: (ambulanceId) =>
    apiRequest(`/ambulances/${encodeURIComponent(ambulanceId)}/assignments/active`),
  updateAmbulanceAssignmentStage: (ambulanceId, assignmentId, status, hospitalId = null) =>
    apiRequest(`/ambulances/${encodeURIComponent(ambulanceId)}/assignments/${encodeURIComponent(assignmentId)}/status`, {
      method: 'PATCH', body: JSON.stringify({ status, ...(hospitalId ? { hospital_id: hospitalId } : {}) }),
    }),

  listHospitals: () => apiRequest('/hospitals'),

  listDispatches: ({ ambulanceId, activeOnly } = {}) => {
    const params = new URLSearchParams()
    if (ambulanceId) params.set('ambulance_id', ambulanceId)
    if (activeOnly) params.set('active_only', 'true')
    const qs = params.toString()
    return apiRequest(`/dispatches${qs ? `?${qs}` : ''}`)
  },
  calculateDispatchRoute: (dispatchId, routePhase) =>
    apiRequest(`/dispatches/${dispatchId}/route`, {
      method: 'POST',
      body: JSON.stringify({ route_phase: routePhase }),
    }),

  listCheckpoints: () => apiRequest('/police/checkpoints'),
  listOfficerAlerts: (officerId) => apiRequest(`/police/${encodeURIComponent(officerId)}/alerts`),
  updatePoliceAlertStatus: (alertId, status) =>
    apiRequest(`/police/alerts/${encodeURIComponent(alertId)}/status`, {
      method: 'PATCH', body: JSON.stringify({ status }),
    }),
  listPoliceNotifications: ({ status } = {}) => {
    const params = new URLSearchParams()
    if (status && status !== 'All') params.set('status', status)
    const qs = params.toString()
    return apiRequest(`/police/notifications${qs ? `?${qs}` : ''}`)
  },
  acknowledgePoliceNotification: (notificationId) =>
    apiRequest(`/police/notifications/${notificationId}/acknowledge`, {
      method: 'POST',
    }),
  updatePoliceNotificationStatus: (notificationId, status) =>
    apiRequest(`/police/notifications/${notificationId}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    }),
}
