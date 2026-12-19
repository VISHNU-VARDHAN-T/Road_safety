import { NavLink } from 'react-router-dom'
import { Activity, Ambulance, Building2, LayoutDashboard, RadioTower, Siren, Users, Route } from 'lucide-react'
import Brand from './Brand'

const links = [
  { to: '/dispatcher', label: 'Overview', icon: LayoutDashboard, end: true },
  { to: '/dispatcher/incidents', label: 'Incidents', icon: Siren },
  { to: '/dispatcher/ambulances', label: 'Ambulance fleet', icon: Ambulance },
  { to: '/dispatcher/police', label: 'Police coordination', icon: RadioTower },
  { to: '/dispatcher/hospitals', label: 'Hospitals', icon: Building2 },
]

export default function Sidebar() {
  return (
    <aside className="sidebar">
      <Brand />
      <div className="sidebar-label">OPERATIONS</div>
      <nav className="side-nav">
        {links.map(({ to, label, icon: Icon, end }) => (
          <NavLink key={to} to={to} end={end} className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
            <Icon size={18} /><span>{label}</span>
            {label === 'Incidents' && <b className="nav-count">3</b>}
          </NavLink>
        ))}
      </nav>
      <div className="sidebar-label role-label">ROLE PREVIEWS</div>
      <nav className="side-nav">
        <NavLink to="/ambulance" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}><Ambulance size={18} /><span>Ambulance app</span></NavLink>
        <NavLink to="/police" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}><Users size={18} /><span>Police app</span></NavLink>
      </nav>
      <div className="sidebar-bottom">
        <div className="system-card"><div className="system-icon"><Activity size={17} /></div><div><strong>System operational</strong><small>Demo environment</small></div><span className="green-indicator" /></div>
        <div className="sidebar-foot">RESQCORRIDOR · PROTOTYPE 0.1</div>
      </div>
    </aside>
  )
}
