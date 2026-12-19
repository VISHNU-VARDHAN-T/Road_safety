import { Navigate, Route, Routes } from 'react-router-dom'
import DispatcherPage from './pages/DispatcherPage'
import AmbulancePage from './pages/AmbulancePage'
import PolicePage from './pages/PolicePage'

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/dispatcher" replace />} />
      <Route path="/dispatcher/*" element={<DispatcherPage />} />
      <Route path="/ambulance" element={<AmbulancePage />} />
      <Route path="/police" element={<PolicePage />} />
      <Route path="*" element={<Navigate to="/dispatcher" replace />} />
    </Routes>
  )
}
