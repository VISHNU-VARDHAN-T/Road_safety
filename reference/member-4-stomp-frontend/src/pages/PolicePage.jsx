import { useEffect, useState } from 'react'
import { BellRing, Check, Clock3, MapPin, RadioTower, ShieldCheck, Siren, TriangleAlert } from 'lucide-react'
import StatusPill from '../components/StatusPill'
import { policeUnits } from '../lib/demoData'
import { getPoliceAlerts, isDemoMode, updatePoliceAlertStatus } from '../lib/member4Api'
import { useSpringRealtime } from '../lib/realtime'

const OFFICER_ID = import.meta.env.VITE_POLICE_OFFICER_ID || 'TP-042'

function normaliseAlert(alert) {
  const rawStatus = String(alert.status || 'Pending').toUpperCase()
  const statusLabels = { PENDING: 'Pending', ACKNOWLEDGED: 'Acknowledged', CLEARING: 'Clearing', CLEARED: 'Cleared', UNABLE_TO_CLEAR: 'Unable to clear' }
  return {
    id: alert.id || alert.alertId,
    name: alert.checkpointName || alert.name || 'Assigned checkpoint',
    officer: alert.officerName || alert.officer || 'Assigned officer',
    eta: alert.etaLabel || alert.eta || '—',
    status: statusLabels[rawStatus] || alert.status || 'Pending',
    ambulanceId: alert.ambulanceId || 'AP-108-021',
    routeName: alert.routeName || 'Assigned emergency route',
  }
}

export default function PolicePage() {
  const [units, setUnits] = useState(policeUnits)
  const [error, setError] = useState('')
  const [busyId, setBusyId] = useState(null)
  const { connection, lastEvent, publish, demoMode } = useSpringRealtime([
    `/topic/police/${OFFICER_ID}/alerts`,
    `/topic/police/${OFFICER_ID}/status`,
  ])

  useEffect(() => {
    if (isDemoMode) return
    getPoliceAlerts(OFFICER_ID)
      .then((response) => {
        const rows = Array.isArray(response) ? response : (response?.alerts || [])
        setUnits(rows.map(normaliseAlert))
      })
      .catch((err) => setError(`Could not load alerts: ${err.message}`))
  }, [])

  useEffect(() => {
    if (!lastEvent?.body) return
    const alert = lastEvent.body
    if (alert.alertId || alert.id) {
      const incoming = normaliseAlert(alert)
      setUnits((existing) => {
        const found = existing.some((item) => item.id === incoming.id)
        return found ? existing.map((item) => item.id === incoming.id ? { ...item, ...incoming } : item) : [incoming, ...existing]
      })
    }
  }, [lastEvent])

  const update = async (alert, nextStatus) => {
    setBusyId(alert.id)
    setError('')
    const destination = `/app/police/${OFFICER_ID}/alerts/${alert.id}/status`
    const message = {
      alertId: alert.id,
      officerId: OFFICER_ID,
      status: nextStatus.toUpperCase().replaceAll(' ', '_'),
      updatedAt: new Date().toISOString(),
    }
    const result = publish(destination, message)
    try {
      if (!demoMode && !result.sent) await updatePoliceAlertStatus(alert.id, nextStatus.toUpperCase().replaceAll(' ', '_'))
      setUnits((all) => all.map((unit) => unit.id === alert.id ? { ...unit, status: nextStatus } : unit))
    } catch (err) {
      setError(`Could not update alert ${alert.id}: ${err.message}`)
    } finally {
      setBusyId(null)
    }
  }

  const connectionLabel = connection === 'connected' ? 'Connected' : connection === 'demo' ? 'Demo mode' : connection

  return <div className="role-page police-page">
    <header className="role-top"><div className="role-brand"><div className="brand-mark amber-mark"><ShieldCheck size={21} /></div><div><strong>ResQCorridor</strong><small>TRAFFIC POLICE COORDINATION</small></div></div><StatusPill tone="success" dot>On duty</StatusPill></header>
    <div className="role-content police-content">
      <div className="role-welcome"><div><div className="eyebrow">TRAFFIC CONTROL · {OFFICER_ID}</div><h1>Route coordination alerts</h1><p>Review emergency route requests assigned to your checkpoint.</p></div><div className="unit-badge amber-unit"><RadioTower size={20} /><span>{OFFICER_ID}</span></div></div>
      <div className="alert-banner"><div className="alert-symbol"><BellRing size={20} /></div><div><strong>Emergency route coordination</strong><span>Review alerts for ambulances approaching your assigned route segment.</span></div><StatusPill tone="danger">High priority</StatusPill></div>
      <div className="role-info-row police-connection-row"><div className="info-tile"><RadioTower size={18} /><div><strong>Live connection</strong><span>{connectionLabel}</span></div></div><div className="info-tile"><BellRing size={18} /><div><strong>Active alerts</strong><span>{units.filter((u) => u.status !== 'Cleared').length} requiring attention</span></div></div></div>
      {error && <div className="notice" role="alert"><TriangleAlert size={15} /> {error}</div>}
      <div className="police-alert-list">{units.map((u) => <article className="panel police-alert-card" key={u.id}>
        <div className="alert-card-head"><div className="checkpoint-symbol"><RadioTower size={17} /></div><div className="record-primary"><strong>{u.name}</strong><small>{u.id} · {u.officer}</small></div><StatusPill tone={u.status === 'Pending' ? 'warning' : u.status === 'Clearing' ? 'info' : u.status === 'Unable to clear' ? 'danger' : 'success'} dot>{u.status}</StatusPill></div>
        <div className="alert-route-details"><span><Siren size={15} /> Ambulance {u.ambulanceId || 'AP-108-021'}</span><span><MapPin size={15} /> {u.routeName || 'Assigned emergency route'}</span><span><Clock3 size={15} /> ETA {u.eta}</span></div>
        <div className="alert-actions">
          {u.status === 'Pending' && <button className="primary-button" disabled={busyId === u.id} onClick={() => update(u, 'Acknowledged')}><Check size={16} /> Acknowledge</button>}
          {u.status === 'Acknowledged' && <button className="secondary-button" disabled={busyId === u.id} onClick={() => update(u, 'Clearing')}>Start coordination</button>}
          {u.status === 'Clearing' && <button className="success-button" disabled={busyId === u.id} onClick={() => update(u, 'Cleared')}><Check size={16} /> Mark cleared</button>}
          {u.status === 'Cleared' && <span className="cleared-note"><Check size={15} /> Status updated</span>}
          {(u.status === 'Pending' || u.status === 'Acknowledged' || u.status === 'Clearing') && <button className="secondary-button" disabled={busyId === u.id} onClick={() => update(u, 'Unable to clear')}>Unable to clear</button>}
          {u.status === 'Unable to clear' && <span className="cleared-note">Officer reported unable to clear</span>}
          {busyId === u.id && <span className="form-note">Updating…</span>}
        </div>
      </article>)}</div>
      <div className="notice"><strong>Operational safety:</strong> These alerts are coordination requests. Actual traffic control and road clearance remain with authorised police personnel. Do not assume a route is clear until the officer updates its status.</div>
    </div>
  </div>
}
