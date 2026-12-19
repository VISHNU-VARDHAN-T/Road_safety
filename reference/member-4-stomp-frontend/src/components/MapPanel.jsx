import { MapContainer, TileLayer, CircleMarker, Polyline, Popup, ZoomControl } from 'react-leaflet'
import { ambulances, incident, policeUnits, routeCoordinates } from '../lib/demoData'
import { Crosshair, Layers, MapPin } from 'lucide-react'

export default function MapPanel() {
  return (
    <section className="panel map-panel">
      <div className="panel-heading map-heading">
        <div>
          <div className="eyebrow">LIVE OPERATIONS</div>
          <h2>Response map</h2>
          <p>Demonstration locations · Vijayawada</p>
        </div>
        <div className="map-legend">
          <span><i className="legend-dot red" /> Incident</span>
          <span><i className="legend-dot blue" /> Ambulance</span>
          <span><i className="legend-dot amber" /> Police</span>
        </div>
      </div>
      <div className="map-wrap">
        <MapContainer center={incident.coordinates} zoom={14} scrollWheelZoom={false} zoomControl={false}>
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          <ZoomControl position="bottomright" />
          <Polyline positions={routeCoordinates} pathOptions={{ color: '#2563eb', weight: 5, opacity: 0.9, dashArray: '9 7' }} />
          <CircleMarker center={incident.coordinates} radius={10} pathOptions={{ color: '#fff', weight: 3, fillColor: '#ef4444', fillOpacity: 1 }}>
            <Popup><strong>{incident.id}</strong><br />{incident.location}<br />{incident.type}</Popup>
          </CircleMarker>
          {ambulances.map((unit) => (
            <CircleMarker key={unit.id} center={unit.position} radius={7} pathOptions={{ color: '#fff', weight: 2, fillColor: unit.status === 'Assigned' ? '#2563eb' : '#0f9f83', fillOpacity: 1 }}>
              <Popup><strong>{unit.unit}</strong><br />{unit.status}<br />ETA: {unit.eta}</Popup>
            </CircleMarker>
          ))}
          {policeUnits.map((unit) => (
            <CircleMarker key={unit.id} center={unit.position} radius={6} pathOptions={{ color: '#fff', weight: 2, fillColor: '#e79a26', fillOpacity: 1 }}>
              <Popup><strong>{unit.id}</strong><br />{unit.name}<br />{unit.status}</Popup>
            </CircleMarker>
          ))}
        </MapContainer>
        <div className="map-chip"><span className="pulse-dot" /> DEMO TRACKING ACTIVE</div>
        <div className="map-tool"><Layers size={16} /><span>Map layers</span></div>
      </div>
      <div className="map-footer"><span><MapPin size={14} /> Route: Unit 21 → Benz Circle</span><span><Crosshair size={14} /> Sample GPS coordinates</span></div>
    </section>
  )
}
