import { Bell, Clock3, LogOut, Wifi, WifiOff } from 'lucide-react'
import { useAuth } from '../context/AuthContext'

export default function Topbar({
  title = 'Control centre',
  subtitle = 'Monitor and coordinate active emergency responses',
  wsStatus = 'connected',
  pendingCount = 0,
}) {
  const { user, logout } = useAuth()
  const initials = (user?.full_name || 'AD')
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0].toUpperCase())
    .join('')

  return (
    <header className="topbar">
      <div className="topbar-title">
        <div>
          <h1>{title}</h1>
          <p>{subtitle}</p>
        </div>
      </div>
      <div className="topbar-actions">
        <div className={`ws-pill ${wsStatus === 'connected' ? 'online' : 'reconnecting'}`}>
          {wsStatus === 'connected' ? <Wifi size={14} /> : <WifiOff size={14} />}
          <span>{wsStatus === 'connected' ? 'REALTIME CONNECTED' : 'RECONNECTING'}</span>
        </div>
        <div className="local-time">
          <Clock3 size={15} />
          <span>DEMO PROTOTYPE</span>
        </div>
        <div className="icon-button notification-button" title="Pending police acknowledgements">
          <Bell size={18} />
          {pendingCount > 0 && <i />}
        </div>
        <div className="profile">
          <div className="avatar">{initials}</div>
          <div className="profile-text">
            <strong>{user?.full_name || 'Admin Desk'}</strong>
            <small>{user?.role || 'DISPATCHER'}</small>
          </div>
          <button type="button" className="icon-button" title="Sign out" onClick={logout}>
            <LogOut size={15} />
          </button>
        </div>
      </div>
    </header>
  )
}
