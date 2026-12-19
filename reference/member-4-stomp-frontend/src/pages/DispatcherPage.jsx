import { useState } from 'react'
import { Ambulance, ArrowRight, ArrowUpRight, Clock3, MapPin, Plus, RadioTower, Siren, Users, Activity, CheckCircle2, ChevronRight } from 'lucide-react'
import { Link } from 'react-router-dom'
import Sidebar from '../components/Sidebar'
import Topbar from '../components/Topbar'
import MetricCard from '../components/MetricCard'
import StatusPill from '../components/StatusPill'
import MapPanel from '../components/MapPanel'
import { ambulances, hospitals, incident, policeUnits } from '../lib/demoData'

function Overview() {
  const [showCreate, setShowCreate] = useState(false)
  const [created, setCreated] = useState(false)
  return (
    <>
      <div className="page-actions"><div><div className="eyebrow">TUESDAY · DEMONSTRATION SCENARIO</div><h2 className="section-title">Emergency overview</h2></div><button className="primary-button" onClick={() => setShowCreate(true)}><Plus size={17} /> Register incident</button></div>
      <div className="metric-grid">
        <MetricCard label="Active incidents" value="03" note="1 high priority" icon={Siren} tone="red" />
        <MetricCard label="Available ambulances" value="08" note="Across demo zone" icon={Ambulance} tone="blue" />
        <MetricCard label="Police notified" value="12" note="3 acknowledgements pending" icon={RadioTower} tone="amber" />
        <MetricCard label="Average dispatch" value="02:48" note="Illustrative demo metric" icon={Clock3} tone="green" />
      </div>
      <div className="main-grid">
        <MapPanel />
        <section className="panel incident-panel">
          <div className="panel-heading"><div><div className="eyebrow">NEEDS ATTENTION</div><h2>Priority incident</h2></div><StatusPill tone="danger" dot>HIGH</StatusPill></div>
          <div className="incident-id-row"><span className="incident-id">{incident.id}</span><span className="muted">Reported {incident.reportedAt}</span></div>
          <h3>{incident.type}</h3>
          <p className="location-line"><MapPin size={15} /> {incident.location}</p>
          <div className="incident-divider" />
          <div className="response-step"><div className="step-icon blue-bg"><Ambulance size={17} /></div><div className="step-copy"><strong>ALS Unit 21 assigned</strong><span>AP-108-021 · R. Kumar</span></div><StatusPill tone="info">En route</StatusPill></div>
          <div className="response-step"><div className="step-icon amber-bg"><RadioTower size={17} /></div><div className="step-copy"><strong>Police coordination</strong><span>2 of 3 checkpoints updated</span></div><StatusPill tone="warning">In progress</StatusPill></div>
          <div className="eta-box"><div><span>ESTIMATED ARRIVAL</span><strong>06 <small>min</small></strong></div><div className="eta-trend"><ArrowUpRight size={15} /> Route estimate</div></div>
          <button className="text-button" onClick={() => setShowCreate(true)}>Open incident details <ArrowRight size={15} /></button>
        </section>
      </div>
      <div className="lower-grid">
        <section className="panel table-panel">
          <div className="panel-heading"><div><div className="eyebrow">RESOURCE STATUS</div><h2>Ambulance fleet</h2></div><Link className="view-link" to="/dispatcher/ambulances">View fleet <ArrowUpRight size={15} /></Link></div>
          <div className="table-scroll"><table><thead><tr><th>UNIT</th><th>TYPE</th><th>STATUS</th><th>ETA</th></tr></thead><tbody>{ambulances.map((a) => <tr key={a.id}><td><strong>{a.id}</strong><small>{a.driver}</small></td><td>{a.type}</td><td><StatusPill tone={a.status === 'Assigned' ? 'info' : 'success'} dot>{a.status}</StatusPill></td><td className="table-eta">{a.eta}</td></tr>)}</tbody></table></div>
        </section>
        <section className="panel police-summary">
          <div className="panel-heading"><div><div className="eyebrow">ROUTE COORDINATION</div><h2>Police checkpoints</h2></div><Link className="view-link" to="/dispatcher/police">View all <ArrowUpRight size={15} /></Link></div>
          <div className="checkpoint-list">{policeUnits.map((p) => <div className="checkpoint-item" key={p.id}><div className="checkpoint-symbol"><RadioTower size={16} /></div><div className="checkpoint-copy"><strong>{p.id} · {p.name.split('·')[1]}</strong><small>{p.officer}</small></div><StatusPill tone={p.status === 'Pending' ? 'warning' : p.status === 'Clearing' ? 'info' : 'success'}>{p.status}</StatusPill></div>)}</div>
        </section>
      </div>
      {showCreate && <div className="modal-backdrop" onClick={() => setShowCreate(false)}><div className="modal" onClick={(e) => e.stopPropagation()}><div className="modal-head"><div><div className="eyebrow">DISPATCH WORKSPACE</div><h2>Register new incident</h2></div><button className="close-button" onClick={() => setShowCreate(false)}>×</button></div>{created ? <div className="success-state"><CheckCircle2 size={34} /><strong>Demo incident added</strong><span>This is a frontend-only confirmation. Connect the Spring Boot endpoint to persist incidents.</span></div> : <form onSubmit={(e) => { e.preventDefault(); setCreated(true) }} className="incident-form"><label>Incident type<select required><option value="">Select type</option><option>Road collision</option><option>Pedestrian accident</option><option>Vehicle breakdown</option><option>Other emergency</option></select></label><div className="form-row"><label>Severity<select><option>High</option><option>Medium</option><option>Critical</option><option>Low</option></select></label><label>Priority<select><option>Immediate</option><option>Urgent</option><option>Routine</option></select></label></div><label>Incident location<input required placeholder="Enter address or landmark" /></label><label>Additional notes<textarea rows="3" placeholder="Brief incident details" /></label><button className="primary-button full-button" type="submit">Create demo incident <ArrowRight size={16} /></button><p className="form-note">Demo form only · no emergency service is contacted.</p></form>}</div></div>}
    </>
  )
}

function ListPage({ type }) {
  const config = {
    incidents: { title: 'Incidents', subtitle: 'Review and manage reported emergencies', rows: [{ id: incident.id, name: incident.type, detail: incident.location, status: 'En route', tone: 'info' }, { id: 'RC-2026-0141', name: 'Pedestrian accident', detail: 'Auto Nagar, Vijayawada', status: 'Awaiting unit', tone: 'warning' }, { id: 'RC-2026-0140', name: 'Vehicle collision', detail: 'Governorpet, Vijayawada', status: 'Closed', tone: 'success' }] },
    ambulances: { title: 'Ambulance fleet', subtitle: 'Availability, capability and dispatch status', rows: ambulances.map((a) => ({ id: a.id, name: a.unit, detail: `${a.driver} · ${a.distance} away`, status: a.status, tone: a.status === 'Assigned' ? 'info' : 'success', eta: a.eta })) },
    police: { title: 'Police coordination', subtitle: 'Route notifications and checkpoint acknowledgements', rows: policeUnits.map((p) => ({ id: p.id, name: p.name, detail: p.officer, status: p.status, tone: p.status === 'Pending' ? 'warning' : p.status === 'Clearing' ? 'info' : 'success', eta: p.eta })) },
    hospitals: { title: 'Hospitals', subtitle: 'Review registered hospitals and recorded capabilities', rows: hospitals.map((h) => ({ id: h.id, name: h.name, detail: h.capability, status: h.availability, tone: 'neutral', eta: h.eta })) },
  }[type]
  return <><div className="page-actions"><div><div className="eyebrow">RESOURCE MANAGEMENT</div><h2 className="section-title">{config.title}</h2><p className="section-subtitle">{config.subtitle}</p></div><button className="secondary-button"><Activity size={16} /> Demo records</button></div><section className="panel records-panel"><div className="records-toolbar"><div className="search-input"><span>⌕</span><input placeholder={`Search ${config.title.toLowerCase()}...`} /></div><span className="muted">{config.rows.length} sample records</span></div><div className="record-list">{config.rows.map((r) => <div className="record-row" key={r.id}><div className="record-symbol"><Activity size={18} /></div><div className="record-primary"><strong>{r.name}</strong><small>{r.id} · {r.detail}</small></div>{r.eta && <span className="record-eta">{r.eta}</span>}<StatusPill tone={r.tone}>{r.status}</StatusPill><ChevronRight size={17} className="muted-icon" /></div>)}</div></section><div className="notice"><strong>Prototype data:</strong> These are sample records for UI development. Connect the Spring Boot APIs before using operational data.</div></>
}

export default function DispatcherPage() {
  // The inner route is read from the browser path; keep the shell common across dispatcher pages.
  const path = window.location.pathname
  const page = path.split('/')[2]
  const isOverview = !page
  const titles = { incidents: 'Incident management', ambulances: 'Ambulance fleet', police: 'Police coordination', hospitals: 'Hospital network' }
  return <div className="app-shell"><Sidebar /><main className="main-content"><Topbar title={isOverview ? 'Control centre' : titles[page] || 'Control centre'} /><div className="content-wrap">{isOverview ? <Overview /> : <ListPage type={page} />}</div><footer className="main-footer"><span>ResQCorridor · Emergency response coordination prototype</span><span>All locations and records shown are illustrative demo data.</span></footer></main></div>
}
