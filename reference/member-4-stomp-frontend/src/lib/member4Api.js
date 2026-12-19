const API_BASE = (import.meta.env.VITE_API_BASE_URL || '/api/v1').replace(/\/$/, '')
const DEMO_MODE = import.meta.env.VITE_DEMO_MODE !== 'false'

async function request(path, options = {}) {
  const token = localStorage.getItem('resqcorridor_access_token')
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {}),
    },
  })
  if (!response.ok) {
    const body = await response.text()
    throw new Error(body || `Request failed (${response.status})`)
  }
  if (response.status === 204) return null
  return response.json()
}

export const isDemoMode = DEMO_MODE

export async function getActiveAssignment(ambulanceId) {
  if (DEMO_MODE) return null
  return request(`/ambulances/${encodeURIComponent(ambulanceId)}/assignments/active`)
}

export async function postAmbulanceLocation(ambulanceId, location) {
  if (DEMO_MODE) return { demo: true }
  return request(`/ambulances/${encodeURIComponent(ambulanceId)}/location`, {
    method: 'POST', body: JSON.stringify(location),
  })
}

export async function updateAmbulanceStatus(ambulanceId, assignmentId, status) {
  if (DEMO_MODE) return { demo: true }
  return request(`/ambulances/${encodeURIComponent(ambulanceId)}/assignments/${encodeURIComponent(assignmentId)}/status`, {
    method: 'PATCH', body: JSON.stringify({ status }),
  })
}

export async function getPoliceAlerts(officerId) {
  if (DEMO_MODE) return null
  return request(`/police/${encodeURIComponent(officerId)}/alerts`)
}

export async function updatePoliceAlertStatus(alertId, status) {
  if (DEMO_MODE) return { demo: true }
  return request(`/police/alerts/${encodeURIComponent(alertId)}/status`, {
    method: 'PATCH', body: JSON.stringify({ status }),
  })
}
