import { useCallback, useEffect, useState } from 'react'
import {
  AlertTriangle,
  BellRing,
  Building2,
  Check,
  Clock3,
  LogOut,
  MapPin,
  Navigation,
  RadioTower,
  RefreshCw,
  ShieldCheck,
  Siren,
  Wifi,
  WifiOff,
} from 'lucide-react'
import StatusPill from '../components/StatusPill'
import MapPanel from '../components/MapPanel'
import { useAuth } from '../context/AuthContext'
import { api } from '../lib/api'
import { connectRealtimeChannel } from '../lib/ws'
import { statusTone } from '../lib/demoData'

export default function PolicePage() {
  const { user, token, logout } = useAuth()
  const officerId = user?.police_officer_id || ''

  const [notifications, setNotifications] = useState([])
  const [checkpoints, setCheckpoints] = useState([])
  const [statusFilter, setStatusFilter] = useState('All')
  const [loading, setLoading] = useState(true)
  const [updatingId, setUpdatingId] = useState('')
  const [error, setError] = useState('')
  const [wsStatus, setWsStatus] = useState('connecting')
  const [liveAlert, setLiveAlert] = useState('')

  const loadNotifications = useCallback(async ({ silent = false } = {}) => {
    if (!silent) setLoading(true)
    setError('')
    try {
      const [items, checkpointItems] = await Promise.all([api.listPoliceNotifications(), api.listCheckpoints()])
      setNotifications(items)
      setCheckpoints(checkpointItems)
    } catch (err) {
      setError(err.message || 'Unable to load assigned checkpoint notifications.')
    } finally {
      if (!silent) setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadNotifications()
  }, [loadNotifications])

  useEffect(() => {
    if (!token || !officerId) return undefined
    const disconnect = connectRealtimeChannel(`/ws/police/${officerId}`, {
      token,
      onStatusChange: setWsStatus,
      onEvent: (msg) => {
        setLiveAlert(`New real-time event: ${msg.event.replaceAll('_', ' ')}`)
        loadNotifications({ silent: true })
      },
    })
    return disconnect
  }, [token, officerId, loadNotifications])

  const handleAcknowledge = async (id) => {
    setUpdatingId(id)
    setError('')
    try {
      await api.acknowledgePoliceNotification(id)
      await loadNotifications({ silent: true })
    } catch (err) {
      setError(err.message || 'Failed to acknowledge notification.')
    } finally {
      setUpdatingId('')
    }
  }

  const handleStatusChange = async (id, nextStatus) => {
    setUpdatingId(id)
    setError('')
    try {
      await api.updatePoliceNotificationStatus(id, nextStatus)
      await loadNotifications({ silent: true })
    } catch (err) {
      setError(err.message || 'Failed to update clearance status.')
    } finally {
      setUpdatingId('')
    }
  }

  const filtered = notifications.filter(
    (n) => statusFilter === 'All' || n.status === statusFilter,
  )
  const pendingCount = notifications.filter((n) => n.status === 'Pending').length
  const mapAlert = notifications[0] || null
  const mapAmbulance = mapAlert && Number.isFinite(mapAlert.ambulance_latitude) && Number.isFinite(mapAlert.ambulance_longitude)
    ? [{ id: mapAlert.ambulance_id, unit_name: mapAlert.ambulance_unit || mapAlert.ambulance_id, ambulance_type: 'Emergency unit', driver_name: 'Assigned ambulance', latitude: mapAlert.ambulance_latitude, longitude: mapAlert.ambulance_longitude, status: 'Assigned' }]
    : []
  const mapIncident = mapAlert && Number.isFinite(mapAlert.incident_latitude) && Number.isFinite(mapAlert.incident_longitude)
    ? [{ id: mapAlert.incident_id, incident_type: 'Emergency', location_name: mapAlert.incident_location || 'Incident', latitude: mapAlert.incident_latitude, longitude: mapAlert.incident_longitude, status: 'Active' }]
    : []
  const mapRoute = mapAlert?.route_coordinates?.length >= 2
    ? { route_phase: mapAlert.route_phase, coordinates: mapAlert.route_coordinates, routing_source: 'OSRM' }
    : null

  return (
    <div className="role-page police-page">
      <header className="role-top">
        <div className="role-brand">
          <div className="brand-mark amber-mark">
            <ShieldCheck size={21} />
          </div>
          <div>
            <strong>ResQCorridor</strong>
            <small>TRAFFIC POLICE COORDINATION</small>
          </div>
        </div>
        <div className="role-top-actions">
          <div className={`ws-pill ${wsStatus === 'connected' ? 'online' : 'reconnecting'}`}>
            {wsStatus === 'connected' ? <Wifi size={14} /> : <WifiOff size={14} />}
            <span>{wsStatus === 'connected' ? 'LIVE SYNC' : 'RECONNECTING'}</span>
          </div>
          <StatusPill tone="success" dot>
            On duty
          </StatusPill>
          <button type="button" className="secondary-button" onClick={logout}>
            <LogOut size={14} /> Sign out
          </button>
        </div>
      </header>

      <div className="role-content police-content">
        <div className="role-welcome">
          <div>
            <div className="eyebrow">
              {user?.checkpoint_id || 'CHECKPOINT'} · {user?.checkpoint_name || 'TRAFFIC CONTROL'}
            </div>
            <h1>{user?.full_name || 'Traffic Police Officer'}</h1>
            <p>Review and update emergency corridor clearance alerts assigned to your checkpoint.</p>
          </div>
          <div className="action-cluster">
            <button
              type="button"
              className="secondary-button"
              onClick={() => loadNotifications({ silent: true })}
            >
              <RefreshCw size={15} /> Refresh
            </button>
            <div className="unit-badge amber-unit">
              <RadioTower size={20} />
              <span>{user?.checkpoint_id || officerId}</span>
            </div>
          </div>
        </div>

        {error && (
          <div className="error-banner">
            <AlertTriangle size={16} />
            <span>{error}</span>
          </div>
        )}

        {liveAlert && (
          <div className="live-toast">
            <BellRing size={15} />
            <span>{liveAlert}</span>
            <button type="button" onClick={() => setLiveAlert('')}>
              Dismiss
            </button>
          </div>
        )}

        {pendingCount > 0 && (
          <div className="alert-banner">
            <div className="alert-symbol">
              <BellRing size={20} />
            </div>
            <div>
              <strong>{pendingCount} pending corridor alert(s) require acknowledgement</strong>
              <span>
                Acknowledge and coordinate traffic flow when safe for approaching ambulances.
              </span>
            </div>
            <StatusPill tone="danger">Action needed</StatusPill>
          </div>
        )}

        {mapAlert && (
          <div style={{ marginBottom: 18 }}>
            <MapPanel
              title="Assigned emergency corridor"
              subtitle="Latest active route and ambulance GPS reported by the backend"
              incidents={mapIncident}
              selectedIncident={mapIncident[0] || null}
              ambulances={mapAmbulance}
              checkpoints={checkpoints}
              notifications={notifications}
              activeRoute={mapRoute}
              height={360}
            />
          </div>
        )}

        <div className="police-filter-bar">
          <div className="filter-pills">
            {['All', 'Pending', 'Acknowledged', 'Clearing', 'Cleared', 'Unable to clear'].map((f) => (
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
          <span className="muted">{filtered.length} assigned alert(s)</span>
        </div>

        {loading ? (
          <div className="panel loading-panel">Loading checkpoint notifications...</div>
        ) : filtered.length === 0 ? (
          <div className="panel loading-panel">
            No corridor notifications assigned to your checkpoint in this filter.
          </div>
        ) : (
          <div className="police-alert-list">
            {filtered.map((n) => (
              <article className="panel police-alert-card" key={n.id}>
                <div className="alert-card-head">
                  <div className="checkpoint-symbol">
                    <RadioTower size={17} />
                  </div>
                  <div className="record-primary">
                    <strong>
                      {n.id} · {n.checkpoint_name} (Stop #{n.route_order})
                    </strong>
                    <small>
                      Incident {n.incident_id} · {n.officer_name} ·{' '}
                      {n.route_phase === 'TO_HOSPITAL' ? 'Phase: To Hospital' : 'Phase: To Accident'}
                    </small>
                  </div>
                  <StatusPill tone={statusTone(n.status)} dot>
                    {n.status}
                  </StatusPill>
                </div>

                <div className="alert-route-details">
                  <span>
                    <Siren size={15} /> Ambulance {n.ambulance_id}
                  </span>
                  <span>
                    <MapPin size={15} /> Accident: {n.incident_location || 'See dispatch'}
                  </span>
                  {n.hospital_destination && (
                    <span>
                      <Building2 size={15} /> Hospital: {n.hospital_destination}
                    </span>
                  )}
                  <span>
                    <Navigation size={15} /> {n.route_direction}
                  </span>
                  <span>
                    <Clock3 size={15} /> ETA {n.eta_minutes} min ({n.distance_to_route_meters}m from corridor)
                  </span>
                </div>

                <div className="alert-actions">
                  {n.status === 'Pending' && (
                    <button
                      type="button"
                      className="primary-button"
                      disabled={updatingId === n.id}
                      onClick={() => handleAcknowledge(n.id)}
                    >
                      <Check size={16} />
                      {updatingId === n.id ? 'Updating...' : 'Acknowledge notification'}
                    </button>
                  )}

                  {n.status === 'Acknowledged' && (
                    <button
                      type="button"
                      className="secondary-button"
                      disabled={updatingId === n.id}
                      onClick={() => handleStatusChange(n.id, 'Clearing')}
                    >
                      {updatingId === n.id ? 'Updating...' : 'Start traffic coordination'}
                    </button>
                  )}

                  {n.status === 'Clearing' && (
                    <button
                      type="button"
                      className="success-button"
                      disabled={updatingId === n.id}
                      onClick={() => handleStatusChange(n.id, 'Cleared')}
                    >
                      <Check size={16} />
                      {updatingId === n.id ? 'Updating...' : 'Mark traffic clearance completed'}
                    </button>
                  )}

                  {n.status === 'Cleared' && (
                    <span className="cleared-note">
                      <Check size={15} /> Traffic clearance completed
                    </span>
                  )}

                  {['Pending', 'Acknowledged', 'Clearing'].includes(n.status) && (
                    <button type="button" className="secondary-button" disabled={updatingId === n.id} onClick={() => handleStatusChange(n.id, 'Unable to clear')}>
                      Unable to clear
                    </button>
                  )}
                  {n.status === 'Unable to clear' && <span className="cleared-note">Officer reported unable to clear</span>}
                </div>
              </article>
            ))}
          </div>
        )}

        <div className="notice">
          <strong>Coordination notice:</strong> ResQCorridor does not automatically control traffic
          signals or clear roads. All physical traffic direction and road clearance remain the
          responsibility of authorised traffic police officers.
        </div>
      </div>
    </div>
  )
}
