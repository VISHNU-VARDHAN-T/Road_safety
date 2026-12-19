import { useCallback, useEffect, useRef, useState } from 'react'
import {
  Ambulance, ArrowRight, CheckCircle2, Clock3, MapPin, Navigation,
  Radio, ShieldCheck, Signal, SignalHigh, TriangleAlert,
} from 'lucide-react'
import { incident } from '../lib/demoData'
import StatusPill from '../components/StatusPill'
import MapPanel from '../components/MapPanel'
import { startBrowserGps, startDemoGps } from '../lib/gps'
import { useSpringRealtime } from '../lib/realtime'
import {
  getActiveAssignment, isDemoMode, postAmbulanceLocation, updateAmbulanceStatus,
} from '../lib/member4Api'

const AMBULANCE_ID = import.meta.env.VITE_AMBULANCE_ID || 'AP-108-021'
const ASSIGNMENT_ID = import.meta.env.VITE_ASSIGNMENT_ID || 'ASG-DEMO-0142'
const stages = [
  { label: 'Assigned', code: 'ASSIGNED' },
  { label: 'En route to scene', code: 'EN_ROUTE_TO_SCENE' },
  { label: 'Arrived at scene', code: 'ARRIVED_AT_SCENE' },
  { label: 'Patient onboard', code: 'PATIENT_ONBOARD' },
  { label: 'En route to hospital', code: 'EN_ROUTE_TO_HOSPITAL' },
  { label: 'Arrived at hospital', code: 'ARRIVED_AT_HOSPITAL' },
]

export default function AmbulancePage() {
  const [stage, setStage] = useState(1)
  const [assignment, setAssignment] = useState(null)
  const [position, setPosition] = useState(null)
  const [gpsActive, setGpsActive] = useState(false)
  const [gpsError, setGpsError] = useState('')
  const [actionError, setActionError] = useState('')
  const [lastLocationAt, setLastLocationAt] = useState('Not started')
  const [busy, setBusy] = useState(false)
  const { connection, lastEvent, publish, demoMode } = useSpringRealtime([
    `/topic/ambulances/${AMBULANCE_ID}/assignment`,
    `/topic/ambulances/${AMBULANCE_ID}/location`,
    `/topic/ambulances/${AMBULANCE_ID}/status`,
  ])

  useEffect(() => {
    if (isDemoMode) return
    getActiveAssignment(AMBULANCE_ID)
      .then((data) => {
        setAssignment(data)
        const activeStatus = stages.findIndex((item) => item.code === data?.status)
        if (activeStatus >= 0) setStage(activeStatus)
      })
      .catch((error) => setActionError(`Could not load active assignment: ${error.message}`))
  }, [])

  useEffect(() => {
    if (!lastEvent?.body) return
    const body = lastEvent.body
    if (body.latitude && body.longitude) setPosition(body)
    if (body.status) {
      const found = stages.findIndex((item) => item.code === body.status)
      if (found >= 0) setStage(found)
    }
  }, [lastEvent])

  const receivePosition = useCallback(async (location) => {
    setPosition(location)
    setLastLocationAt(new Date().toLocaleTimeString())
    const destination = `/app/ambulances/${AMBULANCE_ID}/location`
    const sent = publish(destination, { ambulanceId: AMBULANCE_ID, ...location })
    if (!demoMode && !sent.sent) {
      try {
        await postAmbulanceLocation(AMBULANCE_ID, location)
      } catch (error) {
        setGpsError(`Location update failed: ${error.message}`)
      }
    }
  }, [demoMode, publish])

  const stopTrackingRef = useRef(null)
  const stopTracking = () => {
    stopTrackingRef.current?.()
    stopTrackingRef.current = null
    setGpsActive(false)
  }

  const startTracking = () => {
    setGpsError('')
    if (gpsActive) return
    if (demoMode) {
      stopTrackingRef.current = startDemoGps(receivePosition, 3000)
    } else {
      stopTrackingRef.current = startBrowserGps(receivePosition, (error) => {
        setGpsError(error.message || 'Unable to read device location.')
        setGpsActive(false)
      })
    }
    setGpsActive(true)
  }

  useEffect(() => () => stopTrackingRef.current?.(), [])

  const advanceStage = async () => {
    const next = Math.min(stage + 1, stages.length - 1)
    const status = stages[next].code
    setBusy(true)
    setActionError('')
    const result = publish(`/app/ambulances/${AMBULANCE_ID}/status`, {
      ambulanceId: AMBULANCE_ID,
      assignmentId: assignment?.assignmentId || ASSIGNMENT_ID,
      status,
      updatedAt: new Date().toISOString(),
    })
    try {
      if (!demoMode && !result.sent) {
        await updateAmbulanceStatus(AMBULANCE_ID, assignment?.assignmentId || ASSIGNMENT_ID, status)
      }
      setStage(next)
    } catch (error) {
      setActionError(`Status update failed: ${error.message}`)
    } finally {
      setBusy(false)
    }
  }

  const connectionLabel = connection === 'connected' ? 'Connected' : connection === 'demo' ? 'Demo mode' : connection
  const incidentId = assignment?.incidentId || incident.id
  const incidentType = assignment?.incidentType || incident.type
  const incidentLocation = assignment?.incidentLocation || incident.location
  const etaMinutes = assignment?.etaMinutes ?? 6

  return <div className="role-page ambulance-page">
    <header className="role-top">
      <div className="role-brand"><div className="brand-mark"><Ambulance size={21} /></div><div><strong>ResQCorridor</strong><small>AMBULANCE RESPONSE</small></div></div>
      <StatusPill tone="success" dot>On duty</StatusPill>
    </header>
    <div className="role-content">
      <div className="role-welcome">
        <div><div className="eyebrow">UNIT {AMBULANCE_ID} · ALS</div><h1>Ambulance response</h1><p>Active assignment, route progress and location sharing.</p></div>
        <div className="unit-badge"><Ambulance size={20} /><span>UNIT 21</span></div>
      </div>
      <div className="role-grid">
        <section className="panel assignment-card">
          <div className="panel-heading"><div><div className="eyebrow">ACTIVE ASSIGNMENT</div><h2>{incidentId}</h2></div><StatusPill tone="info" dot>In progress</StatusPill></div>
          <h3>{incidentType}</h3>
          <p className="location-line"><MapPin size={15} /> {incidentLocation}</p>
          <div className="ambulance-eta"><span>ESTIMATED ARRIVAL</span><strong>{String(etaMinutes).padStart(2, '0')} <small>MIN</small></strong></div>
          <div className="stage-list">{stages.map((item, index) => <div key={item.code} className={`stage-button ${index < stage ? 'done' : ''} ${index === stage ? 'current' : ''}`}>
            <span className="stage-check">{index < stage ? <CheckCircle2 size={16} /> : index + 1}</span><span>{item.label}</span>{index === stage && <small>Current</small>}
          </div>)}</div>
          <button className="primary-button full-button" onClick={advanceStage} disabled={busy || stage >= stages.length - 1}>
            {busy ? 'Updating…' : 'Update response status'} <ArrowRight size={16} />
          </button>
          {actionError && <p className="form-note" role="alert">{actionError}</p>}
          <p className="form-note">Status changes are sent to Spring Boot when live mode is enabled.</p>
        </section>
        <div className="role-map"><MapPanel /></div>
      </div>
      <div className="role-info-row">
        <div className="info-tile"><Navigation size={18} /><div><strong>Assigned route</strong><span>Unit 21 → Incident location</span></div></div>
        <div className="info-tile"><Radio size={18} /><div><strong>Dispatch connection</strong><span>{connectionLabel}</span></div></div>
        <div className="info-tile"><ShieldCheck size={18} /><div><strong>Location sharing</strong><span>{gpsActive ? 'Active response session' : 'Not sharing'}</span></div></div>
      </div>
      <section className="panel gps-panel">
        <div className="panel-heading"><div><div className="eyebrow">LOCATION TELEMETRY</div><h2>Ambulance GPS</h2></div><StatusPill tone={gpsActive ? 'success' : 'warning'} dot>{gpsActive ? 'Sharing' : 'Stopped'}</StatusPill></div>
        <div className="gps-grid">
          <div><span>Latitude</span><strong>{position?.latitude?.toFixed(6) ?? '—'}</strong></div>
          <div><span>Longitude</span><strong>{position?.longitude?.toFixed(6) ?? '—'}</strong></div>
          <div><span>Last update</span><strong>{lastLocationAt}</strong></div>
          <div><span>Source</span><strong>{position?.source || '—'}</strong></div>
        </div>
        <div className="gps-actions">
          {!gpsActive ? <button className="primary-button" onClick={startTracking}><SignalHigh size={16} /> {demoMode ? 'Start demo GPS' : 'Start GPS sharing'}</button> : <button className="secondary-button" onClick={stopTracking}><Signal size={16} /> Stop sharing</button>}
          <span className="form-note">{demoMode ? 'Demo mode moves along sample route coordinates every 3 seconds.' : 'Live mode uses device location permission. Use HTTPS or localhost.'}</span>
        </div>
        {gpsError && <p className="form-note" role="alert"><TriangleAlert size={14} /> {gpsError}</p>}
      </section>
    </div>
  </div>
}
