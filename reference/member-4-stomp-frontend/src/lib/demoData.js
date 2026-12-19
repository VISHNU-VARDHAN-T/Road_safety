// Clearly labelled demonstration records. Replace these with API responses.
export const incident = {
  id: 'RC-2026-0142',
  type: 'Road collision',
  severity: 'High',
  reportedAt: '14:32',
  location: 'Benz Circle, Vijayawada',
  coordinates: [16.5062, 80.6480],
  status: 'Ambulance en route',
}

export const ambulances = [
  { id: 'AP-108-021', unit: 'ALS Unit 21', type: 'ALS', status: 'Assigned', eta: '06 min', distance: '2.4 km', driver: 'R. Kumar', position: [16.5190, 80.6380] },
  { id: 'AP-108-034', unit: 'BLS Unit 34', type: 'BLS', status: 'Available', eta: '09 min', distance: '3.8 km', driver: 'S. Reddy', position: [16.4930, 80.6610] },
  { id: 'AP-108-016', unit: 'ALS Unit 16', type: 'ALS', status: 'Available', eta: '12 min', distance: '5.1 km', driver: 'M. Rao', position: [16.5320, 80.6740] },
]

export const policeUnits = [
  { id: 'TP-042', name: 'Checkpoint 04 · MG Road', officer: 'Officer P. Naidu', eta: '04 min', status: 'Acknowledged', position: [16.5120, 80.6410] },
  { id: 'TP-018', name: 'Checkpoint 07 · Benz Circle', officer: 'Officer K. Prasad', eta: '06 min', status: 'Clearing', position: [16.5010, 80.6510] },
  { id: 'TP-031', name: 'Checkpoint 09 · NTR Circle', officer: 'Officer A. Teja', eta: '08 min', status: 'Pending', position: [16.5210, 80.6580] },
]

export const hospitals = [
  { id: 'H-01', name: 'Government General Hospital', capability: 'Trauma · Emergency', availability: 'Demo: capacity available', eta: '14 min' },
  { id: 'H-02', name: 'City Care Medical Centre', capability: 'Emergency · ICU', availability: 'Demo: verify capacity', eta: '11 min' },
  { id: 'H-03', name: 'Andhra Hospital', capability: 'Emergency · Surgery', availability: 'Demo: verify capacity', eta: '17 min' },
]

export const routeCoordinates = [
  [16.5190, 80.6380],
  [16.5158, 80.6410],
  [16.5125, 80.6430],
  [16.5090, 80.6450],
  [16.5062, 80.6480],
]
