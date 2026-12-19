import { Bell, ChevronDown, Clock3, Menu, Search } from 'lucide-react'

export default function Topbar({ title = 'Control centre', subtitle = 'Monitor and coordinate active emergency responses' }) {
  return (
    <header className="topbar">
      <div className="topbar-title"><div className="mobile-brand"><Menu size={19} /></div><div><h1>{title}</h1><p>{subtitle}</p></div></div>
      <div className="topbar-actions">
        <div className="local-time"><Clock3 size={15} /><span>DEMO MODE</span></div>
        <button className="icon-button" aria-label="Search"><Search size={18} /></button>
        <button className="icon-button notification-button" aria-label="Notifications"><Bell size={18} /><i /></button>
        <div className="profile"><div className="avatar">AD</div><div className="profile-text"><strong>Admin Desk</strong><small>Dispatcher</small></div><ChevronDown size={15} /></div>
      </div>
    </header>
  )
}
