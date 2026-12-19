import { Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider, roleHomePath, useAuth } from './context/AuthContext'
import LoginPage from './pages/LoginPage'
import DispatcherPage from './pages/DispatcherPage'
import AmbulancePage from './pages/AmbulancePage'
import PolicePage from './pages/PolicePage'

function ProtectedRoute({ allowedRoles, children }) {
  const { user, loading } = useAuth()
  if (loading) {
    return <div className="auth-loading">Verifying ResQCorridor session...</div>
  }
  if (!user) {
    return <Navigate to="/login" replace />
  }
  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return <Navigate to={roleHomePath(user.role)} replace />
  }
  return children
}

function HomeRedirect() {
  const { user, loading } = useAuth()
  if (loading) {
    return <div className="auth-loading">Loading ResQCorridor...</div>
  }
  if (!user) {
    return <Navigate to="/login" replace />
  }
  return <Navigate to={roleHomePath(user.role)} replace />
}

export default function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/" element={<HomeRedirect />} />
        <Route
          path="/dispatcher/*"
          element={
            <ProtectedRoute allowedRoles={['DISPATCHER']}>
              <DispatcherPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/ambulance"
          element={
            <ProtectedRoute allowedRoles={['AMBULANCE']}>
              <AmbulancePage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/police"
          element={
            <ProtectedRoute allowedRoles={['POLICE']}>
              <PolicePage />
            </ProtectedRoute>
          }
        />
        <Route path="*" element={<HomeRedirect />} />
      </Routes>
    </AuthProvider>
  )
}
