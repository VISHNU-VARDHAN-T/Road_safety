// Reference Vijayawada demonstration constants and preset landmarks for dispatcher map picking.
// Operational data is fetched dynamically from the FastAPI + PostgreSQL/PostGIS backend.

export const VIJAYAWADA_CENTER = [16.5062, 80.6480]

export const PRESET_LOCATIONS = [
  { label: 'Benz Circle, Vijayawada', lat: 16.5062, lng: 80.6480 },
  { label: 'MG Road · PVP Square, Vijayawada', lat: 16.5112, lng: 80.6438 },
  { label: 'NTR Circle, Vijayawada', lat: 16.5048, lng: 80.6538 },
  { label: 'Auto Nagar Gate, Vijayawada', lat: 16.5005, lng: 80.6710 },
  { label: 'Ramavarappadu Ring, Vijayawada', lat: 16.5145, lng: 80.6648 },
  { label: 'Governorpet Junction, Vijayawada', lat: 16.5135, lng: 80.6295 },
]

export const AMBULANCE_STAGES = [
  'Assigned',
  'En route to accident',
  'Arrived at accident',
  'Patient onboard',
  'En route to hospital',
  'Arrived at hospital',
  'Completed',
]

export const DEMO_ACCOUNTS = [
  { label: 'Dispatcher Desk', username: 'dispatcher', role: 'DISPATCHER', note: '108/112 control centre' },
  { label: 'ALS Unit 21 (R. Kumar)', username: 'amb21', role: 'AMBULANCE', note: 'Active assignment AP-108-021' },
  { label: 'ALS Unit 16 (M. Rao)', username: 'amb16', role: 'AMBULANCE', note: 'Standby unit AP-108-016' },
  { label: 'Police · MG Road (P. Naidu)', username: 'police_naidu', role: 'POLICE', note: 'Checkpoint TP-042 · OFF-042' },
  { label: 'Police · Benz Circle (K. Prasad)', username: 'police_prasad', role: 'POLICE', note: 'Checkpoint TP-018 · OFF-018' },
  { label: 'Police · NTR Circle (A. Teja)', username: 'police_teja', role: 'POLICE', note: 'Checkpoint TP-031 · OFF-031' },
  { label: 'Police · Ramavarappadu Ring (R. Varma)', username: 'police_varma', role: 'POLICE', note: 'Checkpoint TP-055 · OFF-055' },
  { label: 'Police · Eluru Road (S. Babu)', username: 'police_babu', role: 'POLICE', note: 'Checkpoint TP-063 · OFF-063' },
  { label: 'Police · Auto Nagar Gate (M. Devi)', username: 'police_devi', role: 'POLICE', note: 'Checkpoint TP-071 · OFF-071' },
]

export function statusTone(status) {
  const s = (status || '').toLowerCase()
  if (s === 'critical' || s === 'high' || s === 'immediate' || s === 'reported' || s === 'unable to clear') return 'danger'
  if (s === 'pending' || s === 'urgent' || s === 'arrived at accident') return 'warning'
  if (
    s === 'assigned' ||
    s === 'en route to accident' ||
    s === 'patient onboard' ||
    s === 'en route to hospital' ||
    s === 'clearing'
  ) {
    return 'info'
  }
  if (
    s === 'available' ||
    s === 'acknowledged' ||
    s === 'cleared' ||
    s === 'arrived at hospital' ||
    s === 'completed'
  ) {
    return 'success'
  }
  return 'neutral'
}
