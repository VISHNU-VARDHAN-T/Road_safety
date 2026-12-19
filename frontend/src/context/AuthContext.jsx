import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { api, clearAuthSession, getStoredToken, getStoredUser, saveAuthSession } from '../lib/api'

const AuthContext = createContext(null)

export function roleHomePath(role) {
  if (role === 'AMBULANCE') return '/ambulance'
  if (role === 'POLICE') return '/police'
  return '/dispatcher'
}

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => getStoredToken())
  const [user, setUser] = useState(() => getStoredUser())
  const [loading, setLoading] = useState(() => Boolean(getStoredToken()))

  useEffect(() => {
    let active = true
    if (!token) {
      setLoading(false)
      return undefined
    }
    api
      .me()
      .then((profile) => {
        if (!active) return
        setUser(profile)
        saveAuthSession(token, profile)
      })
      .catch(() => {
        if (!active) return
        clearAuthSession()
        setToken(null)
        setUser(null)
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [token])

  const login = useCallback(async (username, password) => {
    const result = await api.login(username, password)
    saveAuthSession(result.access_token, result.user)
    setToken(result.access_token)
    setUser(result.user)
    return result.user
  }, [])

  const logout = useCallback(() => {
    clearAuthSession()
    setToken(null)
    setUser(null)
  }, [])

  return (
    <AuthContext.Provider value={{ token, user, loading, login, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
