const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1'
const USE_MOCK_DATA = import.meta.env.VITE_USE_MOCK_DATA !== 'false'

/**
 * Small fetch wrapper for the Spring Boot API.
 * Add the access token/header strategy agreed with the backend team here.
 */
export async function apiRequest(path, options = {}) {
  if (USE_MOCK_DATA) {
    throw new Error('Mock mode is enabled. Connect a real endpoint after the Spring Boot API is ready.')
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
  })

  if (!response.ok) {
    const message = await response.text()
    throw new Error(message || `API request failed: ${response.status}`)
  }

  if (response.status === 204) return null
  return response.json()
}

export const isMockMode = USE_MOCK_DATA
