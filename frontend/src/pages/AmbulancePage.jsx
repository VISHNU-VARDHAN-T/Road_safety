import { useCallback, useEffect, useRef, useState } from 'react'
import {
  AlertTriangle,
  Ambulance,
  ArrowRight,
  Building2,
  CheckCircle2,
  LogOut,
  MapPin,
  Navigation,
  Radio,
  RadioTower,
  RefreshCw,
  ShieldCheck,
  Wifi,
  WifiOff,
} from 'lucide-react'
import StatusPill from '../components/StatusPill'
import MapPanel from '../components/MapPanel'
import { useAuth } from '../context/AuthContext'
import { api } from '../lib/api'
import { connectRealtimeChannel } from '../lib/ws'
import { AMBULANCE_STAGES, statusTone } from '../lib/demoData'

export default function AmbulancePage() {
  const { user, token, logout } = useAuth()
  const ambulanceId = user?.ambulance_id || 'AP-108-021'

  const [ambulance, setAmbulance] = useState(null)
  const [activeDispatch, setActiveDispatch] = useState(null)
  const [incident, setIncident] = useState(null)
  const [hospitals, setHospitals] = useState([])
  const [checkpoints, setCheckpoints] = useState([])
  const [selectedHospitalId, setSelectedHospitalId] = useState('')

  const [loading, setLoading] = useState(true)
  const [updating, setUpdating] = useState(false)
  const [error, setError] = useState('')
  const [wsStatus, setWsStatus] = useState('connecting')
  const [liveMessage, setLiveMessage] = useState('')
  const [gpsSharing, setGpsSharing] = useState(false)
  const [simulationActive, setSimulationActive] = useState(false)
  const [gpsError, setGpsError] = useState('')
  const gpsWatchRef = useRef(null)
  const simulationTimerRef = useRef(null)
  const simulationIndexRef = useRef(0)
  const lastGpsPostRef = useRef(0)
  const activeRoute = activeDispatch?.active_route || null
  const notifications = activeDispatch?.police_notifications || []

  const loadWorkspace = useCallback(
    async ({ silent = false } = {}) => {
      if (!silent) setLoading(true)
      setError('')
      try {
        const [amb, dispatches, hospList, cpList] = await Promise.all([
          api.getAmbulance(ambulanceId),
          api.listDispatches({ ambulanceId, activeOnly: true }),
          api.listHospitals(),
          api.listCheckpoints(),
        ])
        setAmbulance(amb)
        setHospitals(hospList)
        setCheckpoints(cpList)

        const currentDispatch = dispatches[0] || null
        setActiveDispatch(currentDispatch)
        if (currentDispatch) {
          setSelectedHospitalId(currentDispatch.hospital_id || hospList[0]?.id || '')
          const inc = await api.getIncident(currentDispatch.incident_id)
          setIncident(inc)
        } else {
          setIncident(null)
        }
      } catch (err) {
        setError(err.message || 'Unable to load ambulance workspace.')
      } finally {
        if (!silent) setLoading(false)
      }
    },
    [ambulanceId],
  )

  useEffect(() => {
    loadWorkspace()
  }, [loadWorkspace])

  useEffect(() => {
    if (!token || !ambulanceId) return undefined
    const disconnect = connectRealtimeChannel(`/ws/ambulance/${ambulanceId}`, {
      token,
      onStatusChange: setWsStatus,
      onEvent: (msg) => {
        setLiveMessage(`Real-time update: ${msg.event.replaceAll('_', ' ')}`)
        loadWorkspace({ silent: true })
      },
    })
    return disconnect
  }, [token, ambulanceId, loadWorkspace])


  const stopGpsSharing = useCallback(() => {
    if (gpsWatchRef.current !== null && navigator.geolocation) {
      navigator.geolocation.clearWatch(gpsWatchRef.current)
    }
    gpsWatchRef.current = null
    setGpsSharing(false)
  }, [])

  const stopRouteSimulation = useCallback(() => {
    if (simulationTimerRef.current !== null) {
      window.clearInterval(simulationTimerRef.current)
    }
    simulationTimerRef.current = null
    setSimulationActive(false)
  }, [])

  const publishLocation = useCallback(async (latitude, longitude, source, accuracy = null) => {
    const location = {
      latitude, longitude,
      accuracy_meters: accuracy,
      recorded_at: new Date().toISOString(),
      source,
    }
    setAmbulance((current) => current ? ({
      ...current, latitude, longitude, updated_at: new Date().toISOString(),
    }) : current)
    try {
      const result = await api.updateAmbulanceLocation(ambulanceId, location)
      if (result?.rerouted) {
        setLiveMessage('Route deviation detected. A new route and police updates have been issued.')
        loadWorkspace({ silent: true })
      } else if (result?.deviation?.off_route) {
        setLiveMessage('Off-route position detected. The reroute cooldown is still active or the GPS fix was not accurate enough; try again after the cooldown.')
      } else if (source === 'simulated-gps') {
        setLiveMessage('Simulated route position shared with dispatcher and assigned police.')
      } else {
        setLiveMessage('Live GPS location shared with the dispatcher.')
      }
    } catch (err) {
      setGpsError(err.message || 'Could not send location to the server.')
    }
  }, [ambulanceId, loadWorkspace])

  const startGpsSharing = useCallback(() => {
    setGpsError('')
    if (!navigator.geolocation) {
      setGpsError('This browser/device does not support GPS location sharing.')
      return
    }
    if (!activeDispatch) {
      setGpsError('GPS sharing is available only during an active dispatch.')
      return
    }
    if (gpsWatchRef.current !== null) return
    stopRouteSimulation()

    gpsWatchRef.current = navigator.geolocation.watchPosition(
      async (position) => {
        const now = Date.now()
        if (now - lastGpsPostRef.current < 2500) return
        lastGpsPostRef.current = now
        await publishLocation(
          position.coords.latitude,
          position.coords.longitude,
          'browser-gps',
          Number.isFinite(position.coords.accuracy) ? position.coords.accuracy : null,
        )
      },
      (err) => setGpsError(err.message || 'GPS permission or location error.'),
      { enableHighAccuracy: true, maximumAge: 1500, timeout: 12000 },
    )
    setGpsSharing(true)
  }, [activeDispatch, publishLocation, stopRouteSimulation])

  const startRouteSimulation = useCallback(() => {
    setGpsError('')
    if (!activeDispatch || !activeRoute || !Array.isArray(activeRoute.coordinates) || activeRoute.coordinates.length < 2) {
      setGpsError('There is no active route to simulate yet.')
      return
    }
    stopGpsSharing()
    stopRouteSimulation()
    const points = activeRoute.coordinates
    const step = Math.max(1, Math.floor((points.length - 1) / 24))
    simulationIndexRef.current = 0
    setSimulationActive(true)
    const publishNextPoint = async () => {
      const index = Math.min(simulationIndexRef.current, points.length - 1)
      const point = points[index]
      simulationIndexRef.current = Math.min(index + step, points.length - 1)
      await publishLocation(Number(point[0]), Number(point[1]), 'simulated-gps', 8)
      if (index >= points.length - 1) {
        stopRouteSimulation()
        setLiveMessage('The simulated ambulance reached the route endpoint. Update the response stage to continue.')
      }
    }
    publishNextPoint()
    simulationTimerRef.current = window.setInterval(publishNextPoint, 2500)
  }, [activeDispatch, activeRoute, publishLocation, stopGpsSharing, stopRouteSimulation])

  const simulateRouteDeviation = useCallback(async () => {
    setGpsError('')
    if (!activeDispatch || !activeRoute || !Array.isArray(activeRoute.coordinates) || activeRoute.coordinates.length < 2) {
      setGpsError('There is no active route to test deviation against.')
      return
    }
    stopGpsSharing()
    stopRouteSimulation()
    const midpoint = activeRoute.coordinates[Math.floor(activeRoute.coordinates.length / 2)]
    // A synthetic ~440 m northward offset creates a clear off-route test point
    // in the Vijayawada demonstration area. The backend still applies its
    // normal GPS-confidence and reroute-cooldown checks.
    await publishLocation(Number(midpoint[0]) + 0.004, Number(midpoint[1]), 'simulated-gps', 5)
  }, [activeDispatch, activeRoute, publishLocation, stopGpsSharing, stopRouteSimulation])

  useEffect(() => () => {
    if (gpsWatchRef.current !== null && navigator.geolocation) navigator.geolocation.clearWatch(gpsWatchRef.current)
    if (simulationTimerRef.current !== null) window.clearInterval(simulationTimerRef.current)
  }, [])

  useEffect(() => {
    if (!activeDispatch || activeDispatch.response_stage === 'Completed') {
      stopGpsSharing()
      stopRouteSimulation()
    }
  }, [activeDispatch, stopGpsSharing, stopRouteSimulation])

  const currentStageIndex = activeDispatch
    ? AMBULANCE_STAGES.indexOf(activeDispatch.response_stage)
    : -1
  const nextStage =
    currentStageIndex >= 0 && currentStageIndex < AMBULANCE_STAGES.length - 1
      ? AMBULANCE_STAGES[currentStageIndex + 1]
      : null

  const updateStage = async (targetStage) => {
    if (!targetStage) return
    setUpdating(true)
    setError('')
    try {
      const hospitalArg =
        targetStage === 'Patient onboard' || targetStage === 'En route to hospital'
          ? activeDispatch?.hospital_id || selectedHospitalId || null
          : null
      await api.updateAmbulanceStatus(ambulanceId, targetStage, hospitalArg)
      await loadWorkspace({ silent: true })
      setLiveMessage(`Updated response stage to "${targetStage}".`)
    } catch (err) {
      setError(err.message || 'Failed to update ambulance status.')
    } finally {
      setUpdating(false)
    }
  }

  return (
    <div className="role-page ambulance-page">
      <header className="role-top">
        <div className="role-brand">
          <div className="brand-mark">
            <Ambulance size={21} />
          </div>
          <div>
            <strong>ResQCorridor</strong>
            <small>AMBULANCE RESPONSE WORKSPACE</small>
          </div>
        </div>
        <div className="role-top-actions">
          <div className={`ws-pill ${wsStatus === 'connected' ? 'online' : 'reconnecting'}`}>
            {wsStatus === 'connected' ? <Wifi size={14} /> : <WifiOff size={14} />}
            <span>{wsStatus === 'connected' ? 'LIVE SYNC' : 'RECONNECTING'}</span>
          </div>
          <StatusPill tone={statusTone(ambulance?.status || 'Available')} dot>
            {ambulance?.status || 'On duty'}
          </StatusPill>
          <button type="button" className="secondary-button" onClick={logout}>
            <LogOut size={14} /> Sign out
          </button>
        </div>
      </header>

      <div className="role-content">
        <div className="role-welcome">
          <div>
            <div className="eyebrow">
              {ambulance?.id || ambulanceId} · {ambulance?.ambulance_type || 'ALS'} · DEMO UNIT
            </div>
            <h1>{ambulance?.driver_name || user?.full_name}</h1>
            <p>
              View active dispatch assignment, update response stage, and coordinate route clearance.
            </p>
          </div>
          <div className="action-cluster">
            <button
              type="button"
              className="secondary-button"
              onClick={() => loadWorkspace({ silent: true })}
            >
              <RefreshCw size={15} /> Refresh
            </button>
            {activeDispatch && (gpsSharing ? (
              <button type="button" className="secondary-button" onClick={stopGpsSharing}>Stop GPS sharing</button>
            ) : (
              <button type="button" className="primary-button" onClick={startGpsSharing}>Start live GPS</button>
            ))}
            {activeDispatch && (simulationActive ? (
              <button type="button" className="secondary-button" onClick={stopRouteSimulation}>Stop route simulation</button>
            ) : (
              <button type="button" className="secondary-button" onClick={startRouteSimulation} disabled={!activeRoute?.coordinates?.length}>Simulate route</button>
            ))}
            {activeDispatch && (
              <button type="button" className="secondary-button" onClick={simulateRouteDeviation} disabled={!activeRoute?.coordinates?.length}>
                Simulate off-route
              </button>
            )}
            <div className="unit-badge">
              <Ambulance size={20} />
              <span>{ambulance?.unit_name || ambulanceId}</span>
            </div>
          </div>
        </div>

        {error && (
          <div className="error-banner">
            <AlertTriangle size={16} />
            <span>{error}</span>
          </div>
        )}

        {liveMessage && (
          <div className="live-toast">
            <Radio size={15} />
            <span>{liveMessage}</span>
            <button type="button" onClick={() => setLiveMessage('')}>
              Dismiss
            </button>
          </div>
        )}

        {gpsError && <div className="error-banner"><AlertTriangle size={16} /><span>{gpsError}</span></div>}

        {loading ? (
          <div className="panel loading-panel">Loading ambulance assignment...</div>
        ) : !activeDispatch || !incident ? (
          <div className="role-grid">
            <section className="panel assignment-card">
              <div className="panel-heading">
                <div>
                  <div className="eyebrow">STANDBY STATUS</div>
                  <h2>No active dispatch</h2>
                </div>
                <StatusPill tone="success" dot>
                  Available
                </StatusPill>
              </div>
              <p className="location-line" style={{ marginTop: 14 }}>
                This unit is currently available and waiting for dispatcher confirmation. New
                assignments will appear here automatically over WebSocket.
              </p>
            </section>
            <div className="role-map">
              <MapPanel
                title="Unit standby position"
                subtitle="Sample demonstration coordinates · Vijayawada"
                ambulances={ambulance ? [ambulance] : []}
                hospitals={hospitals}
                checkpoints={checkpoints}
                height={420}
              />
            </div>
          </div>
        ) : (
          <>
            <div className="role-grid">
              <section className="panel assignment-card">
                <div className="panel-heading">
                  <div>
                    <div className="eyebrow">ACTIVE DISPATCH · {activeDispatch.id}</div>
                    <h2>{incident.id}</h2>
                  </div>
                  <StatusPill tone={statusTone(activeDispatch.response_stage)} dot>
                    {activeDispatch.response_stage}
                  </StatusPill>
                </div>

                <h3>
                  {incident.incident_type} ({incident.severity})
                </h3>
                <p className="location-line">
                  <MapPin size={15} /> Accident: {incident.location_name}
                </p>
                <p className="location-line" style={{ marginTop: 6 }}>
                  <Building2 size={15} /> Hospital:{' '}
                  {activeDispatch.hospital_name || 'Pending selection (fallback available)'}
                </p>

                {activeRoute && (
                  <div className="ambulance-eta">
                    <span>
                      {activeRoute.route_phase === 'TO_HOSPITAL'
                        ? 'ACTIVE HOSPITAL ROUTE ESTIMATE'
                        : 'ACTIVE ACCIDENT ROUTE ESTIMATE'}
                    </span>
                    <strong>
                      {activeRoute.eta_minutes}{' '}
                      <small>
                        MIN · {activeRoute.distance_km} KM ({activeRoute.routing_source})
                      </small>
                    </strong>
                    {activeRoute.fallback_reason && (
                      <small className="fallback-inline">{activeRoute.fallback_reason}</small>
                    )}
                  </div>
                )}

                {!activeDispatch.hospital_id &&
                  ['Assigned', 'En route to accident', 'Arrived at accident'].includes(
                    activeDispatch.response_stage,
                  ) && (
                    <label className="inline-select-label">
                      Receiving hospital (for Patient onboard route)
                      <select
                        value={selectedHospitalId}
                        onChange={(e) => setSelectedHospitalId(e.target.value)}
                      >
                        {hospitals.map((h) => (
                          <option key={h.id} value={h.id}>
                            {h.name} ({h.availability_status})
                          </option>
                        ))}
                      </select>
                    </label>
                  )}

                <div className="stage-list">
                  {AMBULANCE_STAGES.map((stageName, idx) => {
                    const isDone = idx < currentStageIndex
                    const isCurrent = idx === currentStageIndex
                    const isNext = idx === currentStageIndex + 1
                    return (
                      <button
                        key={stageName}
                        type="button"
                        disabled={updating || !isNext}
                        className={`stage-button ${isDone ? 'done' : ''} ${isCurrent ? 'current' : ''} ${
                          isNext ? 'next-clickable' : ''
                        }`}
                        onClick={() => isNext && updateStage(stageName)}
                      >
                        <span className="stage-check">
                          {isDone ? <CheckCircle2 size={16} /> : idx + 1}
                        </span>
                        <span>{stageName}</span>
                        {isCurrent && <small>Current</small>}
                        {isNext && <small>Next step</small>}
                      </button>
                    )
                  })}
                </div>

                {nextStage && (
                  <button
                    type="button"
                    className="primary-button full-button"
                    disabled={updating}
                    onClick={() => updateStage(nextStage)}
                  >
                    {updating ? 'Updating...' : `Advance to: ${nextStage}`}
                    <ArrowRight size={16} />
                  </button>
                )}

                <p className="form-note">
                  Clicking &ldquo;Patient onboard&rdquo; computes the hospital-bound route and
                  notifies traffic checkpoints along the hospital corridor.
                </p>
              </section>

              <div className="role-map">
                <MapPanel
                  title={
                    activeRoute?.route_phase === 'TO_HOSPITAL'
                      ? 'Hospital transfer route'
                      : 'Accident response route'
                  }
                  subtitle="Route geometry from OSRM (or clearly labelled corridor fallback)"
                  incidents={[incident]}
                  selectedIncident={incident}
                  ambulances={ambulance ? [ambulance] : []}
                  hospitals={hospitals}
                  checkpoints={checkpoints}
                  notifications={notifications}
                  activeRoute={activeRoute}
                  height={445}
                />
              </div>
            </div>

            <div className="role-info-row">
              <div className="info-tile">
                <Navigation size={18} />
                <div>
                  <strong>Active corridor phase</strong>
                  <span>
                    {activeRoute?.route_phase === 'TO_HOSPITAL'
                      ? `Accident → ${activeDispatch.hospital_name}`
                      : `${ambulance?.unit_name} → ${incident.location_name}`}
                  </span>
                </div>
              </div>
              <div className="info-tile">
                <RadioTower size={18} />
                <div>
                  <strong>Corridor police checkpoints</strong>
                  <span>
                    {notifications.filter((n) => n.status === 'Cleared').length} of{' '}
                    {notifications.length} checkpoints cleared
                  </span>
                </div>
              </div>
              <div className="info-tile">
                <ShieldCheck size={18} />
                <div>
                  <strong>Telemetry notice</strong>
                  <span>{gpsSharing ? 'Live browser GPS sharing is active' : simulationActive ? 'Simulated route tracking is active' : 'GPS sharing is off; start live GPS or simulate the route'}</span>
                </div>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  )
}
