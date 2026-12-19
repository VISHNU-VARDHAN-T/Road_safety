import { NavLink } from 'react-router-dom'
import {
  Activity,
  Ambulance,
  Building2,
  LayoutDashboard,
  LogOut,
  RadioTower,
  Siren,
} from 'lucide-react'
import Brand from './Brand'

const links = [
  { to: '/dispatcher', label: 'Overview', icon: LayoutDashboard, end: true },
  { to: '/dispatcher/incidents', label: 'Incidents', icon: Siren },
  { to: '/dispatcher/ambulances', label: 'Ambulance fleet', icon: Ambulance },
  { to: '/dispatcher/police', label: 'Police coordination', icon: RadioTower },
  { to: '/dispatcher/hospitals', label: 'Hospitals', icon: Building2 },
]

export default function Sidebar({ activeIncidentCount = 0, wsStatus = 'connected', onLogout }) {
  return (
    <aside className="sidebar">
      <Brand />
      <div className="sidebar-label">OPERATIONS</div>
      <nav className="side-nav">
        {links.map(({ to, label, icon: Icon, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
          >
            <Icon size={18} />
            <span>{label}</span>
            {label === 'Incidents' && <b className="nav-count">{activeIncidentCount}</b>}
          </NavLink>
        ))}
      </nav>

      <div className="sidebar-bottom">
        <div className="system-card">
          <div className="system-icon">
            <Activity size={17} />
          </div>
          <div>
            <strong>{wsStatus === 'connected' ? 'Live sync active' : 'Sync reconnecting'}</strong>
            <small>FastAPI · PostGIS demo</small>
          </div>
          <span className={`green-indicator ${wsStatus === 'connected' ? '' : 'amber-dot'}`} />
        </div>

        {onLogout && (
          <button type="button" className="sidebar-logout" onClick={onLogout}>
            <LogOut size={15} />
            <span>Sign out / Switch role</span>
          </button>
        )}
        <div className="sidebar-foot">RESQCORRIDOR · PROTOTYPE 1.0</div>
      </div>
    </aside>
  )
}
