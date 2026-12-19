import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  Activity,
  AlertTriangle,
  Ambulance,
  ArrowRight,
  ArrowUpRight,
  Building2,
  CheckCircle2,
  ChevronRight,
  Clock3,
  MapPin,
  PhoneCall,
  Plus,
  RadioTower,
  RefreshCw,
  Search,
  ShieldCheck,
  Siren,
} from 'lucide-react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import Sidebar from '../components/Sidebar'
import Topbar from '../components/Topbar'
import MetricCard from '../components/MetricCard'
import StatusPill from '../components/StatusPill'
import MapPanel from '../components/MapPanel'
import { useAuth } from '../context/AuthContext'
import { api } from '../lib/api'
import { connectRealtimeChannel } from '../lib/ws'
import { PRESET_LOCATIONS, statusTone } from '../lib/demoData'

function formatTime(iso) {
  if (!iso) return '--'
  const dt = new Date(iso)
  if (Number.isNaN(dt.getTime())) return '--'
  return dt.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
}

function localDatetimeInputValue(date = new Date()) {
  const pad = (n) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`
}

function RegisterIncidentModal({ onClose, onCreated }) {
  const [form, setForm] = useState({
    incident_type: 'Road collision',
    severity: 'High',
    priority: 'Immediate',
    location_name: '',
    latitude: '16.5082',
    longitude: '80.6460',
    report_source: '108',
    reported_at: localDatetimeInputValue(),
    description: '',
  })
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [createdIncident, setCreatedIncident] = useState(null)

  const pickedLocation = useMemo(() => {
    const lat = Number.parseFloat(form.latitude)
    const lng = Number.parseFloat(form.longitude)
    if (Number.isFinite(lat) && Number.isFinite(lng)) return { lat, lng }
    return null
  }, [form.latitude, form.longitude])

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    const lat = Number.parseFloat(form.latitude)
    const lng = Number.parseFloat(form.longitude)
    if (!form.location_name.trim()) {
      setError('Please enter an incident location or choose a landmark.')
      return
    }
    if (!Number.isFinite(lat) || lat < -90 || lat > 90 || !Number.isFinite(lng) || lng < -180 || lng > 180) {
      setError('Valid latitude (-90..90) and longitude (-180..180) are required.')
      return
    }

    setSubmitting(true)
    try {
      const payload = {
        incident_type: form.incident_type,
        severity: form.severity,
        priority: form.priority,
        location_name: form.location_name.trim(),
        latitude: lat,
        longitude: lng,
        report_source: form.report_source,
        reported_at: form.reported_at ? new Date(form.reported_at).toISOString() : new Date().toISOString(),
        description: form.description.trim(),
      }
      const created = await api.createIncident(payload)
      setCreatedIncident(created)
      onCreated(created, false)
    } catch (err) {
      setError(err.message || 'Failed to register incident.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal modal-wide" onClick={(e) => e.stopPropagation()}>
        <div className="modal-head">
          <div>
            <div className="eyebrow">DISPATCHER-ASSISTED ENTRY (108 / 112 CALL)</div>
            <h2>Register new incident</h2>
          </div>
          <button type="button" className="close-button" onClick={onClose}>
            ×
          </button>
        </div>

        {createdIncident ? (
          <div className="success-state">
            <CheckCircle2 size={36} />
            <strong>Incident {createdIncident.id} registered in PostgreSQL</strong>
            <span>
              Entered by dispatcher following a <strong>{createdIncident.report_source}</strong> emergency call
              at <strong>{createdIncident.location_name}</strong>. Ready to evaluate ambulance recommendations.
            </span>
            <div className="modal-success-actions">
              <button
                type="button"
                className="primary-button"
                onClick={() => onCreated(createdIncident, true)}
              >
                Open ambulance recommendations <ArrowRight size={16} />
              </button>
              <button type="button" className="secondary-button" onClick={onClose}>
                Close
              </button>
            </div>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="incident-form">
            {error && <div className="error-banner">{error}</div>}

            <div className="form-row">
              <label>
                Incident type
                <select
                  required
                  value={form.incident_type}
                  onChange={(e) => setForm({ ...form, incident_type: e.target.value })}
                >
                  <option>Road collision</option>
                  <option>Multi-vehicle collision</option>
                  <option>Pedestrian accident</option>
                  <option>Two-wheeler crash</option>
                  <option>Medical emergency</option>
                  <option>Other emergency</option>
                </select>
              </label>

              <label>
                Source of report (call received via)
                <select
                  value={form.report_source}
                  onChange={(e) => setForm({ ...form, report_source: e.target.value })}
                >
                  <option value="108">108 – Ambulance Emergency Service</option>
                  <option value="112">112 – Emergency Response Service</option>
                </select>
              </label>
            </div>

            <div className="form-row">
              <label>
                Severity
                <select
                  value={form.severity}
                  onChange={(e) => setForm({ ...form, severity: e.target.value })}
                >
                  <option>Critical</option>
                  <option>High</option>
                  <option>Medium</option>
                  <option>Low</option>
                </select>
              </label>

              <label>
                Priority
                <select
                  value={form.priority}
                  onChange={(e) => setForm({ ...form, priority: e.target.value })}
                >
                  <option>Immediate</option>
                  <option>Urgent</option>
                  <option>Routine</option>
                </select>
              </label>
            </div>

            <div className="form-row">
              <label>
                Incident location
                <input
                  required
                  value={form.location_name}
                  onChange={(e) => setForm({ ...form, location_name: e.target.value })}
                  placeholder="Enter road, junction, or landmark"
                />
              </label>

              <label>
                Reported time
                <input
                  type="datetime-local"
                  value={form.reported_at}
                  onChange={(e) => setForm({ ...form, reported_at: e.target.value })}
                />
              </label>
            </div>

            <div className="preset-chips">
              <span>Quick Vijayawada landmarks:</span>
              {PRESET_LOCATIONS.map((loc) => (
                <button
                  key={loc.label}
                  type="button"
                  className="chip-button"
                  onClick={() =>
                    setForm((prev) => ({
                      ...prev,
                      location_name: loc.label,
                      latitude: String(loc.lat),
                      longitude: String(loc.lng),
                    }))
                  }
                >
                  {loc.label.split(',')[0]}
                </button>
              ))}
            </div>

            <div className="form-row">
              <label>
                Latitude
                <input
                  required
                  type="number"
                  step="0.000001"
                  value={form.latitude}
                  onChange={(e) => setForm({ ...form, latitude: e.target.value })}
                />
              </label>

              <label>
                Longitude
                <input
                  required
                  type="number"
                  step="0.000001"
                  value={form.longitude}
                  onChange={(e) => setForm({ ...form, longitude: e.target.value })}
                />
              </label>
            </div>

            <div className="modal-map-picker">
              <MapPanel
                compact
                height={190}
                pickedLocation={pickedLocation}
                onSelectLocation={({ lat, lng }) =>
                  setForm((prev) => ({
                    ...prev,
                    latitude: String(lat),
                    longitude: String(lng),
                    location_name: prev.location_name || `Pinned coordinates (${lat}, ${lng})`,
                  }))
                }
              />
            </div>

            <label>
              Additional incident description
              <textarea
                rows="2"
                value={form.description}
                onChange={(e) => setForm({ ...form, description: e.target.value })}
                placeholder="Caller details, injured count, lane blockage notes..."
              />
            </label>

            <button className="primary-button full-button" type="submit" disabled={submitting}>
              {submitting ? 'Saving incident...' : 'Save incident & trigger coordination'}
              <ArrowRight size={16} />
            </button>
            <p className="form-note">
              Entered manually by dispatcher following an existing 108/112 call. Prototype does not
              directly connect to live emergency services.
            </p>
          </form>
        )}
      </div>
    </div>
  )
}

export default function DispatcherPage() {
  const location = useLocation()
  const navigate = useNavigate()
  const { token, logout } = useAuth()

  const pathParts = location.pathname.split('/').filter(Boolean)
  const page = pathParts[1] || ''
  const isOverview = !page

  const [metrics, setMetrics] = useState(null)
  const [incidents, setIncidents] = useState([])
  const [ambulances, setAmbulances] = useState([])
  const [hospitals, setHospitals] = useState([])
  const [checkpoints, setCheckpoints] = useState([])
  const [notifications, setNotifications] = useState([])
  const [selectedIncidentId, setSelectedIncidentId] = useState('')

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [wsStatus, setWsStatus] = useState('connecting')
  const [liveBanner, setLiveBanner] = useState('')

  const [showCreateModal, setShowCreateModal] = useState(false)
  const [ambRecs, setAmbRecs] = useState([])
  const [ambRecsLoading, setAmbRecsLoading] = useState(false)
  const [assigningAmbId, setAssigningAmbId] = useState('')

  const [hospRecs, setHospRecs] = useState([])
  const [hospRecsLoading, setHospRecsLoading] = useState(false)
  const [showHospitalPicker, setShowHospitalPicker] = useState(false)
  const [assigningHospId, setAssigningHospId] = useState('')

  const [searchQuery, setSearchQuery] = useState('')
  const [statusFilter, setStatusFilter] = useState('All')

  const refreshAll = useCallback(async ({ silent = false } = {}) => {
    if (!silent) setLoading(true)
    setError('')
    try {
      const [m, incs, ambs, hosps, cps, notifs] = await Promise.all([
        api.getMetrics(),
        api.listIncidents(),
        api.listAmbulances(),
        api.listHospitals(),
        api.listCheckpoints(),
        api.listPoliceNotifications(),
      ])
      setMetrics(m)
      setIncidents(incs)
      setAmbulances(ambs)
      setHospitals(hosps)
      setCheckpoints(cps)
      setNotifications(notifs)

      setSelectedIncidentId((prev) => {
        if (prev && incs.some((i) => i.id === prev)) return prev
        const firstActive = incs.find((i) => i.status !== 'Completed')
        return (firstActive || incs[0])?.id || ''
      })
    } catch (err) {
      setError(err.message || 'Unable to load control centre data.')
    } finally {
      if (!silent) setLoading(false)
    }
  }, [])

  useEffect(() => {
    refreshAll()
  }, [refreshAll])

  useEffect(() => {
    if (!token) return undefined
    const disconnect = connectRealtimeChannel('/ws/dispatcher', {
      token,
      onStatusChange: setWsStatus,
      onEvent: (msg) => {
        const labelMap = {
          incident_created: 'New incident registered',
          ambulance_assigned: 'Ambulance dispatch confirmed',
          hospital_assigned: 'Hospital destination selected',
          route_generated: 'Accident route calculated',
          hospital_route_generated: 'Hospital transfer route updated',
          police_notified: 'Traffic police checkpoints notified',
          police_acknowledged: 'Police officer acknowledged corridor alert',
          police_status_updated: 'Police traffic clearance status updated',
          ambulance_status_updated: 'Ambulance response stage updated',
          ambulance_location_updated: 'Ambulance GPS location updated',
          route_rerouted: 'Ambulance route deviation detected; route and police alerts updated',
          incident_completed: 'Incident marked completed',
        }
        setLiveBanner(labelMap[msg.event] || `Live update: ${msg.event}`)
        refreshAll({ silent: true })
      },
    })
    return disconnect
  }, [token, refreshAll])

  const selectedIncident = useMemo(
    () => incidents.find((i) => i.id === selectedIncidentId) || incidents[0] || null,
    [incidents, selectedIncidentId],
  )

  useEffect(() => {
    setAmbRecs([])
    setHospRecs([])
    setShowHospitalPicker(false)
  }, [selectedIncident?.id])

  const loadAmbulanceRecommendations = async (incId) => {
    if (!incId) return
    setAmbRecsLoading(true)
    setError('')
    try {
      const recs = await api.getAmbulanceRecommendations(incId)
      setAmbRecs(recs)
    } catch (err) {
      setError(err.message || 'Failed to compute ambulance recommendations.')
    } finally {
      setAmbRecsLoading(false)
    }
  }

  const handleConfirmAmbulance = async (rec) => {
    if (!selectedIncident) return
    setAssigningAmbId(rec.ambulance_id)
    setError('')
    try {
      await api.assignAmbulance(selectedIncident.id, {
        ambulance_id: rec.ambulance_id,
        recommendation_reason: rec.recommendation_reason,
      })
      setAmbRecs([])
      await refreshAll({ silent: true })
      setLiveBanner(`Dispatched ${rec.unit_name} to ${selectedIncident.id} and notified corridor checkpoints.`)
    } catch (err) {
      setError(err.message || 'Failed to assign ambulance.')
    } finally {
      setAssigningAmbId('')
    }
  }

  const loadHospitalRecommendations = async (incId) => {
    if (!incId) return
    setShowHospitalPicker(true)
    setHospRecsLoading(true)
    setError('')
    try {
      const recs = await api.getHospitalRecommendations(incId)
      setHospRecs(recs)
    } catch (err) {
      setError(err.message || 'Failed to load hospital recommendations.')
    } finally {
      setHospRecsLoading(false)
    }
  }

  const handleConfirmHospital = async (hospitalId) => {
    if (!selectedIncident) return
    setAssigningHospId(hospitalId)
    setError('')
    try {
      await api.assignHospital(selectedIncident.id, hospitalId)
      setShowHospitalPicker(false)
      await refreshAll({ silent: true })
      setLiveBanner(`Hospital destination confirmed for ${selectedIncident.id}.`)
    } catch (err) {
      setError(err.message || 'Failed to assign hospital.')
    } finally {
      setAssigningHospId('')
    }
  }

  const activeDispatch = selectedIncident?.active_dispatch || null
  const activeRoute = activeDispatch?.active_route || null
  const dispatchNotifications = activeDispatch?.police_notifications || []

  const filteredRows = useMemo(() => {
    const q = searchQuery.trim().toLowerCase()
    if (page === 'incidents') {
      return incidents.filter((inc) => {
        const matchesStatus =
          statusFilter === 'All' ||
          (statusFilter === 'Active' && inc.status !== 'Completed') ||
          inc.status === statusFilter
        const matchesQuery =
          !q ||
          inc.id.toLowerCase().includes(q) ||
          inc.incident_type.toLowerCase().includes(q) ||
          inc.location_name.toLowerCase().includes(q)
        return matchesStatus && matchesQuery
      })
    }
    if (page === 'ambulances') {
      return ambulances.filter((amb) => {
        const matchesStatus =
          statusFilter === 'All' ||
          (statusFilter === 'Assigned' ? amb.status !== 'Available' : amb.status === statusFilter)
        const matchesQuery =
          !q ||
          amb.id.toLowerCase().includes(q) ||
          amb.unit_name.toLowerCase().includes(q) ||
          amb.driver_name.toLowerCase().includes(q)
        return matchesStatus && matchesQuery
      })
    }
    if (page === 'police') {
      return notifications.filter((n) => {
        const matchesStatus = statusFilter === 'All' || n.status === statusFilter
        const matchesQuery =
          !q ||
          n.id.toLowerCase().includes(q) ||
          n.checkpoint_name.toLowerCase().includes(q) ||
          n.officer_name.toLowerCase().includes(q) ||
          n.incident_id.toLowerCase().includes(q) ||
          n.ambulance_id.toLowerCase().includes(q)
        return matchesStatus && matchesQuery
      })
    }
    if (page === 'hospitals') {
      return hospitals.filter((h) => {
        const matchesStatus =
          statusFilter === 'All' || (statusFilter === 'Trauma' ? h.trauma_capable : !h.trauma_capable)
        const matchesQuery =
          !q ||
          h.name.toLowerCase().includes(q) ||
          h.address.toLowerCase().includes(q) ||
          h.emergency_facilities.toLowerCase().includes(q)
        return matchesStatus && matchesQuery
      })
    }
    return []
  }, [page, incidents, ambulances, notifications, hospitals, searchQuery, statusFilter])

  const pageMeta = {
    incidents: {
      title: 'Incident management',
      subtitle: 'All, active, and completed dispatcher-registered emergencies',
      filters: ['All', 'Active', 'Reported', 'En route to accident', 'En route to hospital', 'Completed'],
    },
    ambulances: {
      title: 'Ambulance fleet',
      subtitle: 'Live fleet availability, medical capability, and active assignments',
      filters: ['All', 'Available', 'Assigned'],
    },
    police: {
      title: 'Police coordination',
      subtitle: 'Corridor checkpoint alerts, acknowledgements, and clearance tracking',
      filters: ['All', 'Pending', 'Acknowledged', 'Clearing', 'Cleared'],
    },
    hospitals: {
      title: 'Hospital network',
      subtitle: 'Nearby receiving hospitals (capacity marked as simulated demo data)',
      filters: ['All', 'Trauma'],
    },
  }[page]

  return (
    <div className="app-shell">
      <Sidebar
        activeIncidentCount={metrics?.total_active_incidents ?? 0}
        wsStatus={wsStatus}
        onLogout={logout}
      />

      <main className="main-content">
        <Topbar
          title={isOverview ? 'Control centre' : pageMeta?.title || 'Control centre'}
          subtitle={
            isOverview
              ? 'Dispatcher-assisted coordination across ambulances, traffic police, and hospitals'
              : pageMeta?.subtitle
          }
          wsStatus={wsStatus}
          pendingCount={metrics?.pending_police_acknowledgements ?? 0}
        />

        <div className="content-wrap">
          {error && (
            <div className="error-banner">
              <AlertTriangle size={16} />
              <span>{error}</span>
            </div>
          )}

          {liveBanner && (
            <div className="live-toast">
              <Activity size={15} />
              <span>{liveBanner}</span>
              <button type="button" onClick={() => setLiveBanner('')}>
                Dismiss
              </button>
            </div>
          )}

          {loading ? (
            <div className="panel loading-panel">Loading live operational records from FastAPI...</div>
          ) : isOverview ? (
            <>
              <div className="page-actions">
                <div>
                  <div className="eyebrow">108 / 112 DISPATCHER COORDINATION · VIJAYAWADA DEMO</div>
                  <h2 className="section-title">Emergency overview</h2>
                </div>
                <div className="action-cluster">
                  <button
                    type="button"
                    className="secondary-button"
                    onClick={() => refreshAll({ silent: true })}
                  >
                    <RefreshCw size={15} /> Refresh
                  </button>
                  <button
                    type="button"
                    className="primary-button"
                    onClick={() => setShowCreateModal(true)}
                  >
                    <Plus size={17} /> Register incident
                  </button>
                </div>
              </div>

              <div className="metric-grid metric-grid-6">
                <MetricCard
                  label="Active incidents"
                  value={String(metrics?.total_active_incidents ?? 0).padStart(2, '0')}
                  note={`${metrics?.completed_incidents ?? 0} completed`}
                  icon={Siren}
                  tone="red"
                />
                <MetricCard
                  label="Available ambulances"
                  value={String(metrics?.available_ambulances ?? 0).padStart(2, '0')}
                  note={`of ${metrics?.total_ambulances ?? 0} total units`}
                  icon={Ambulance}
                  tone="blue"
                />
                <MetricCard
                  label="Assigned ambulances"
                  value={String(metrics?.assigned_ambulances ?? 0).padStart(2, '0')}
                  note="On active response"
                  icon={Activity}
                  tone="blue"
                />
                <MetricCard
                  label="Officers notified"
                  value={String(metrics?.police_officers_notified ?? 0).padStart(2, '0')}
                  note="Corridor checkpoints"
                  icon={RadioTower}
                  tone="amber"
                />
                <MetricCard
                  label="Pending police acks"
                  value={String(metrics?.pending_police_acknowledgements ?? 0).padStart(2, '0')}
                  note="Awaiting acknowledgement"
                  icon={ShieldCheck}
                  tone="amber"
                />
                <MetricCard
                  label="Avg dispatch time"
                  value={metrics?.average_dispatch_response_formatted || '--:--'}
                  note="Report to assignment"
                  icon={Clock3}
                  tone="green"
                />
              </div>

              <div className="incident-selector-bar">
                <span className="eyebrow">ACTIVE INCIDENT FOCUS</span>
                <div className="incident-tabs">
                  {incidents.slice(0, 6).map((inc) => (
                    <button
                      key={inc.id}
                      type="button"
                      className={`incident-tab ${selectedIncident?.id === inc.id ? 'selected' : ''}`}
                      onClick={() => setSelectedIncidentId(inc.id)}
                    >
                      <strong>{inc.id}</strong>
                      <span>{inc.location_name.split(',')[0]}</span>
                      <StatusPill tone={statusTone(inc.status)}>{inc.status}</StatusPill>
                    </button>
                  ))}
                </div>
              </div>

              <div className="main-grid">
                <MapPanel
                  incidents={incidents}
                  selectedIncident={selectedIncident}
                  ambulances={ambulances}
                  hospitals={hospitals}
                  checkpoints={checkpoints}
                  notifications={dispatchNotifications}
                  activeRoute={activeRoute}
                  height={380}
                />

                <section className="panel incident-panel">
                  {!selectedIncident ? (
                    <div className="empty-state">
                      No incidents registered yet. Click Register incident to enter a 108/112 call.
                    </div>
                  ) : (
                    <>
                      <div className="panel-heading">
                        <div>
                          <div className="eyebrow">
                            SOURCE: {selectedIncident.report_source} CALL · {selectedIncident.priority.toUpperCase()}
                          </div>
                          <h2>Coordination workflow</h2>
                        </div>
                        <StatusPill tone={statusTone(selectedIncident.severity)} dot>
                          {selectedIncident.severity.toUpperCase()}
                        </StatusPill>
                      </div>

                      <div className="incident-id-row">
                        <span className="incident-id">{selectedIncident.id}</span>
                        <span className="muted">
                          Reported {formatTime(selectedIncident.reported_at)}
                        </span>
                      </div>
                      <h3>{selectedIncident.incident_type}</h3>
                      <p className="location-line">
                        <MapPin size={15} /> {selectedIncident.location_name}
                      </p>
                      {selectedIncident.description && (
                        <p className="incident-desc">{selectedIncident.description}</p>
                      )}

                      <div className="incident-divider" />

                      {!activeDispatch ? (
                        <div className="dispatch-cta-box">
                          <div className="cta-header">
                            <PhoneCall size={16} />
                            <div>
                              <strong>Awaiting dispatcher ambulance confirmation</strong>
                              <span>Evaluate nearest ALS/BLS units before confirming dispatch.</span>
                            </div>
                          </div>
                          <button
                            type="button"
                            className="primary-button full-button"
                            disabled={ambRecsLoading}
                            onClick={() => loadAmbulanceRecommendations(selectedIncident.id)}
                          >
                            {ambRecsLoading ? 'Evaluating ambulances...' : 'Get ambulance recommendations'}
                            <ArrowRight size={15} />
                          </button>

                          {ambRecs.length > 0 && (
                            <div className="rec-list">
                              {ambRecs.map((rec) => (
                                <div
                                  key={rec.ambulance_id}
                                  className={`rec-card ${rec.recommended ? 'top-pick' : ''}`}
                                >
                                  <div className="rec-top">
                                    <div>
                                      <strong>
                                        {rec.unit_name} ({rec.ambulance_id})
                                      </strong>
                                      <small>
                                        {rec.ambulance_type} · Driver: {rec.driver_name}
                                      </small>
                                    </div>
                                    <StatusPill tone={rec.recommended ? 'success' : 'info'}>
                                      {rec.recommended ? 'Recommended' : `${rec.eta_minutes} min`}
                                    </StatusPill>
                                  </div>
                                  <div className="rec-meta">
                                    <span>{rec.distance_km} km</span>
                                    <span>ETA {rec.eta_minutes} min</span>
                                    <span>{rec.routing_source}</span>
                                  </div>
                                  <p className="rec-reason">{rec.recommendation_reason}</p>
                                  <button
                                    type="button"
                                    className="primary-button full-button"
                                    disabled={assigningAmbId === rec.ambulance_id}
                                    onClick={() => handleConfirmAmbulance(rec)}
                                  >
                                    {assigningAmbId === rec.ambulance_id
                                      ? 'Confirming...'
                                      : `Confirm & dispatch ${rec.ambulance_id}`}
                                  </button>
                                </div>
                              ))}
                            </div>
                          )}
                        </div>
                      ) : (
                        <>
                          <div className="response-step">
                            <div className="step-icon blue-bg">
                              <Ambulance size={17} />
                            </div>
                            <div className="step-copy">
                              <strong>{activeDispatch.ambulance_id} assigned</strong>
                              <span>Stage: {activeDispatch.response_stage}</span>
                            </div>
                            <StatusPill tone={statusTone(activeDispatch.response_stage)}>
                              {activeDispatch.response_stage}
                            </StatusPill>
                          </div>

                          <div className="response-step">
                            <div className="step-icon purple-bg">
                              <Building2 size={17} />
                            </div>
                            <div className="step-copy">
                              <strong>
                                {activeDispatch.hospital_name || 'No hospital selected yet'}
                              </strong>
                              <span>
                                {activeDispatch.hospital_id
                                  ? 'Receiving hospital confirmed (demo capacity)'
                                  : 'Select hospital for post-pickup route'}
                              </span>
                            </div>
                            <button
                              type="button"
                              className="inline-action-btn"
                              onClick={() => loadHospitalRecommendations(selectedIncident.id)}
                            >
                              {activeDispatch.hospital_id ? 'Change' : 'Select'}
                            </button>
                          </div>

                          {showHospitalPicker && (
                            <div className="rec-list">
                              {hospRecsLoading ? (
                                <div className="muted">Evaluating nearby hospitals...</div>
                              ) : (
                                hospRecs.map((h) => (
                                  <div
                                    key={h.hospital_id}
                                    className={`rec-card ${h.recommended ? 'top-pick' : ''}`}
                                  >
                                    <div className="rec-top">
                                      <div>
                                        <strong>{h.name}</strong>
                                        <small>{h.emergency_facilities}</small>
                                      </div>
                                      <StatusPill tone={h.trauma_capable ? 'success' : 'neutral'}>
                                        {h.trauma_capable ? 'Trauma' : 'Primary'}
                                      </StatusPill>
                                    </div>
                                    <div className="rec-meta">
                                      <span>{h.distance_km} km</span>
                                      <span>ETA {h.eta_minutes} min</span>
                                      <span>{h.availability_status}</span>
                                    </div>
                                    <button
                                      type="button"
                                      className="secondary-button full-button"
                                      disabled={assigningHospId === h.hospital_id}
                                      onClick={() => handleConfirmHospital(h.hospital_id)}
                                    >
                                      {assigningHospId === h.hospital_id
                                        ? 'Saving...'
                                        : 'Confirm receiving hospital'}
                                    </button>
                                  </div>
                                ))
                              )}
                            </div>
                          )}

                          <div className="response-step">
                            <div className="step-icon amber-bg">
                              <RadioTower size={17} />
                            </div>
                            <div className="step-copy">
                              <strong>Police corridor coordination</strong>
                              <span>
                                {dispatchNotifications.filter((n) => n.status === 'Cleared').length} of{' '}
                                {dispatchNotifications.length} checkpoints cleared
                              </span>
                            </div>
                            <StatusPill
                              tone={
                                dispatchNotifications.some((n) => n.status === 'Pending')
                                  ? 'warning'
                                  : 'success'
                              }
                            >
                              {activeRoute?.route_phase === 'TO_HOSPITAL'
                                ? 'Hospital route'
                                : 'Accident route'}
                            </StatusPill>
                          </div>

                          {activeRoute && (
                            <div className="eta-box">
                              <div>
                                <span>
                                  {activeRoute.route_phase === 'TO_HOSPITAL'
                                    ? 'TO HOSPITAL ETA'
                                    : 'TO ACCIDENT ETA'}
                                </span>
                                <strong>
                                  {activeRoute.eta_minutes} <small>min ({activeRoute.distance_km} km)</small>
                                </strong>
                              </div>
                              <div className="eta-trend">
                                <ArrowUpRight size={15} /> {activeRoute.routing_source}
                              </div>
                            </div>
                          )}
                        </>
                      )}
                    </>
                  )}
                </section>
              </div>

              <div className="lower-grid">
                <section className="panel table-panel">
                  <div className="panel-heading">
                    <div>
                      <div className="eyebrow">RESOURCE STATUS</div>
                      <h2>Ambulance fleet</h2>
                    </div>
                    <Link className="view-link" to="/dispatcher/ambulances">
                      View fleet <ArrowUpRight size={15} />
                    </Link>
                  </div>
                  <div className="table-scroll">
                    <table>
                      <thead>
                        <tr>
                          <th>UNIT</th>
                          <th>TYPE</th>
                          <th>STATUS</th>
                          <th>DRIVER</th>
                        </tr>
                      </thead>
                      <tbody>
                        {ambulances.map((a) => (
                          <tr key={a.id}>
                            <td>
                              <strong>{a.id}</strong>
                              <small>{a.unit_name}</small>
                            </td>
                            <td>{a.ambulance_type}</td>
                            <td>
                              <StatusPill tone={statusTone(a.status)} dot>
                                {a.status}
                              </StatusPill>
                            </td>
                            <td>{a.driver_name}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </section>

                <section className="panel police-summary">
                  <div className="panel-heading">
                    <div>
                      <div className="eyebrow">CORRIDOR ALERTS</div>
                      <h2>Police checkpoints</h2>
                    </div>
                    <Link className="view-link" to="/dispatcher/police">
                      View all <ArrowUpRight size={15} />
                    </Link>
                  </div>
                  <div className="checkpoint-list">
                    {(dispatchNotifications.length > 0 ? dispatchNotifications : notifications.slice(0, 5)).map(
                      (n) => (
                        <div className="checkpoint-item" key={n.id}>
                          <div className="checkpoint-symbol">
                            <RadioTower size={16} />
                          </div>
                          <div className="checkpoint-copy">
                            <strong>
                              #{n.route_order} · {n.checkpoint_name}
                            </strong>
                            <small>
                              {n.officer_name} · {n.route_phase === 'TO_HOSPITAL' ? 'To Hospital' : 'To Accident'} · ETA{' '}
                              {n.eta_minutes} min
                            </small>
                          </div>
                          <StatusPill tone={statusTone(n.status)}>{n.status}</StatusPill>
                        </div>
                      ),
                    )}
                    {dispatchNotifications.length === 0 && notifications.length === 0 && (
                      <div className="empty-state">No police notifications generated yet.</div>
                    )}
                  </div>
                </section>
              </div>
            </>
          ) : (
            <>
              <div className="page-actions">
                <div>
                  <div className="eyebrow">OPERATIONS MANAGEMENT</div>
                  <h2 className="section-title">{pageMeta?.title}</h2>
                  <p className="section-subtitle">{pageMeta?.subtitle}</p>
                </div>
                <div className="action-cluster">
                  {page === 'incidents' && (
                    <button
                      type="button"
                      className="primary-button"
                      onClick={() => setShowCreateModal(true)}
                    >
                      <Plus size={16} /> Register incident
                    </button>
                  )}
                  <button
                    type="button"
                    className="secondary-button"
                    onClick={() => refreshAll({ silent: true })}
                  >
                    <RefreshCw size={15} /> Refresh
                  </button>
                </div>
              </div>

              <section className="panel records-panel">
                <div className="records-toolbar">
                  <div className="search-input">
                    <Search size={15} />
                    <input
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                      placeholder={`Search ${page}...`}
                    />
                  </div>
                  <div className="filter-pills">
                    {(pageMeta?.filters || ['All']).map((f) => (
                      <button
                        key={f}
                        type="button"
                        className={`filter-pill ${statusFilter === f ? 'active' : ''}`}
                        onClick={() => setStatusFilter(f)}
                      >
                        {f}
                      </button>
                    ))}
                  </div>
                  <span className="muted">{filteredRows.length} records</span>
                </div>

                <div className="record-list">
                  {filteredRows.length === 0 && (
                    <div className="empty-state">No matching records found.</div>
                  )}

                  {page === 'incidents' &&
                    filteredRows.map((inc) => (
                      <div
                        className="record-row clickable-row"
                        key={inc.id}
                        onClick={() => {
                          setSelectedIncidentId(inc.id)
                          navigate('/dispatcher')
                        }}
                      >
                        <div className="record-symbol">
                          <Siren size={18} />
                        </div>
                        <div className="record-primary">
                          <strong>
                            {inc.id} · {inc.incident_type} ({inc.report_source} call)
                          </strong>
                          <small>
                            {inc.location_name} · Severity: {inc.severity} · Priority: {inc.priority}
                            {inc.active_dispatch ? ` · Unit ${inc.active_dispatch.ambulance_id}` : ''}
                          </small>
                        </div>
                        <StatusPill tone={statusTone(inc.status)} dot>
                          {inc.status}
                        </StatusPill>
                        <ChevronRight size={17} className="muted-icon" />
                      </div>
                    ))}

                  {page === 'ambulances' &&
                    filteredRows.map((amb) => (
                      <div className="record-row" key={amb.id}>
                        <div className="record-symbol">
                          <Ambulance size={18} />
                        </div>
                        <div className="record-primary">
                          <strong>
                            {amb.unit_name} ({amb.id}) · {amb.ambulance_type}
                          </strong>
                          <small>
                            Driver: {amb.driver_name} · Demo coords: ({amb.latitude}, {amb.longitude})
                          </small>
                        </div>
                        <StatusPill tone={statusTone(amb.status)} dot>
                          {amb.status}
                        </StatusPill>
                      </div>
                    ))}

                  {page === 'police' &&
                    filteredRows.map((n) => (
                      <div className="record-row" key={n.id}>
                        <div className="record-symbol">
                          <RadioTower size={18} />
                        </div>
                        <div className="record-primary">
                          <strong>
                            {n.id} · {n.checkpoint_name} (#{n.route_order})
                          </strong>
                          <small>
                            {n.officer_name} · Incident {n.incident_id} · Ambulance {n.ambulance_id} ·{' '}
                            {n.route_phase === 'TO_HOSPITAL' ? 'To Hospital' : 'To Accident'} · {n.route_direction}
                          </small>
                        </div>
                        <span className="record-eta">ETA {n.eta_minutes} min</span>
                        <StatusPill tone={statusTone(n.status)} dot>
                          {n.status}
                        </StatusPill>
                      </div>
                    ))}

                  {page === 'hospitals' &&
                    filteredRows.map((h) => (
                      <div className="record-row" key={h.id}>
                        <div className="record-symbol">
                          <Building2 size={18} />
                        </div>
                        <div className="record-primary">
                          <strong>
                            {h.name} ({h.id})
                          </strong>
                          <small>
                            {h.address} · {h.emergency_facilities} · {h.availability_status}
                          </small>
                        </div>
                        <StatusPill tone={h.trauma_capable ? 'success' : 'neutral'}>
                          {h.trauma_capable ? 'Trauma capable' : 'Primary care'}
                        </StatusPill>
                      </div>
                    ))}
                </div>
              </section>

              <div className="notice">
                <strong>Prototype notice:</strong> Hospital ICU counts, ambulance locations, and police
                statuses are simulated demonstration records stored in PostgreSQL/PostGIS.
              </div>
            </>
          )}
        </div>

        <footer className="main-footer">
          <span>ResQCorridor · Dispatcher-assisted emergency coordination prototype</span>
          <span>Not connected to live 108/112 dispatch systems · Vijayawada demo dataset</span>
        </footer>
      </main>

      {showCreateModal && (
        <RegisterIncidentModal
          onClose={() => setShowCreateModal(false)}
          onCreated={async (created, jumpToRecs) => {
            await refreshAll({ silent: true })
            setSelectedIncidentId(created.id)
            if (jumpToRecs) {
              setShowCreateModal(false)
              navigate('/dispatcher')
              loadAmbulanceRecommendations(created.id)
            }
          }}
        />
      )}
    </div>
  )
}
