import { useEffect, useState } from 'react'
import {
  MapContainer,
  TileLayer,
  CircleMarker,
  Polyline,
  Popup,
  ZoomControl,
  useMap,
  useMapEvents,
} from 'react-leaflet'
import { Crosshair, Layers, MapPin, AlertTriangle } from 'lucide-react'
import { VIJAYAWADA_CENTER } from '../lib/demoData'

function MapViewportSync({ center }) {
  const map = useMap()
  useEffect(() => {
    if (center && Array.isArray(center) && center.length === 2) {
      map.panTo(center, { animate: true, duration: 0.4 })
    }
  }, [center, map])
  return null
}

function MapClickHandler({ onSelectLocation }) {
  useMapEvents({
    click(event) {
      if (onSelectLocation) {
        onSelectLocation({
          lat: Number(event.latlng.lat.toFixed(6)),
          lng: Number(event.latlng.lng.toFixed(6)),
        })
      }
    },
  })
  return null
}

export default function MapPanel({
  title = 'Response map',
  subtitle = 'Demonstration coordinates · Vijayawada',
  incidents = [],
  selectedIncident = null,
  ambulances = [],
  hospitals = [],
  checkpoints = [],
  notifications = [],
  activeRoute = null,
  pickedLocation = null,
  onSelectLocation = null,
  height = 330,
  compact = false,
}) {
  const [showLayers, setShowLayers] = useState(false)
  const [layers, setLayers] = useState({
    incidents: true,
    ambulances: true,
    hospitals: true,
    police: true,
    route: true,
  })

  const toggleLayer = (key) => setLayers((prev) => ({ ...prev, [key]: !prev[key] }))

  const center = pickedLocation
    ? [pickedLocation.lat, pickedLocation.lng]
    : selectedIncident
      ? [selectedIncident.latitude, selectedIncident.longitude]
      : incidents[0]
        ? [incidents[0].latitude, incidents[0].longitude]
        : VIJAYAWADA_CENTER

  const activeNotifByCheckpoint = new Map()
  notifications.forEach((n) => {
    if (!activeRoute || n.route_phase === activeRoute.route_phase) {
      activeNotifByCheckpoint.set(n.checkpoint_id, n)
    }
  })

  const routeColor = activeRoute?.route_phase === 'TO_HOSPITAL' ? '#10b981' : '#2563eb'
  const routeDash = activeRoute?.route_phase === 'TO_HOSPITAL' ? undefined : '9 7'
  const isFallback = activeRoute?.routing_source === 'FALLBACK_ESTIMATE'

  return (
    <section className="panel map-panel">
      {!compact && (
        <div className="panel-heading map-heading">
          <div>
            <div className="eyebrow">LIVE OPERATIONS</div>
            <h2>{title}</h2>
            <p>{subtitle}</p>
          </div>
          <div className="map-legend">
            <span><i className="legend-dot red" /> Incident</span>
            <span><i className="legend-dot blue" /> Ambulance</span>
            <span><i className="legend-dot purple" /> Hospital</span>
            <span><i className="legend-dot amber" /> Police</span>
            <span><i className="legend-dot green" /> Hospital route</span>
          </div>
        </div>
      )}

      <div className="map-wrap" style={{ height }}>
        <MapContainer center={center} zoom={13} scrollWheelZoom={false} zoomControl={false}>
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          <ZoomControl position="bottomright" />
          <MapViewportSync center={center} />
          {onSelectLocation && <MapClickHandler onSelectLocation={onSelectLocation} />}

          {layers.route && activeRoute?.coordinates?.length >= 2 && (
            <Polyline
              positions={activeRoute.coordinates}
              pathOptions={{
                color: routeColor,
                weight: 5,
                opacity: 0.92,
                dashArray: routeDash,
              }}
            />
          )}

          {layers.hospitals &&
            hospitals.map((h) => (
              <CircleMarker
                key={h.id}
                center={[h.latitude, h.longitude]}
                radius={7}
                pathOptions={{
                  color: '#fff',
                  weight: 2,
                  fillColor: '#7c3aed',
                  fillOpacity: 0.95,
                }}
              >
                <Popup>
                  <strong>{h.name}</strong>
                  <br />
                  {h.emergency_facilities}
                  <br />
                  <small>{h.availability_status}</small>
                </Popup>
              </CircleMarker>
            ))}

          {layers.police &&
            checkpoints.map((cp) => {
              const matched = activeNotifByCheckpoint.get(cp.id)
              return (
                <CircleMarker
                  key={cp.id}
                  center={[cp.latitude, cp.longitude]}
                  radius={matched ? 8 : 6}
                  pathOptions={{
                    color: matched ? '#172234' : '#fff',
                    weight: matched ? 2.5 : 2,
                    fillColor: matched?.status === 'Cleared' ? '#16a34a' : '#e79a26',
                    fillOpacity: 1,
                  }}
                >
                  <Popup>
                    <strong>{cp.id} · {cp.name}</strong>
                    <br />
                    {cp.corridor_area}
                    {matched ? (
                      <>
                        <br />
                        Corridor #{matched.route_order} · {matched.status} · ETA {matched.eta_minutes} min
                      </>
                    ) : (
                      <>
                        <br />
                        {cp.on_duty ? 'On duty (standby)' : 'Off duty'}
                      </>
                    )}
                  </Popup>
                </CircleMarker>
              )
            })}

          {layers.ambulances &&
            ambulances.map((unit) => {
              const isAssigned = unit.status !== 'Available'
              return (
                <CircleMarker
                  key={unit.id}
                  center={[unit.latitude, unit.longitude]}
                  radius={isAssigned ? 8 : 7}
                  pathOptions={{
                    color: '#fff',
                    weight: 2.5,
                    fillColor: isAssigned ? '#2563eb' : '#0f9f83',
                    fillOpacity: 1,
                  }}
                >
                  <Popup>
                    <strong>{unit.unit_name} ({unit.id})</strong>
                    <br />
                    Type: {unit.ambulance_type} · Driver: {unit.driver_name}
                    <br />
                    Status: {unit.status}
                  </Popup>
                </CircleMarker>
              )
            })}

          {layers.incidents &&
            incidents.map((inc) => {
              const isSelected = selectedIncident?.id === inc.id
              return (
                <CircleMarker
                  key={inc.id}
                  center={[inc.latitude, inc.longitude]}
                  radius={isSelected ? 11 : 8}
                  pathOptions={{
                    color: '#fff',
                    weight: 3,
                    fillColor: inc.status === 'Completed' ? '#64748b' : '#ef4444',
                    fillOpacity: 1,
                  }}
                >
                  <Popup>
                    <strong>{inc.id} · {inc.incident_type}</strong>
                    <br />
                    {inc.location_name}
                    <br />
                    Severity: {inc.severity} · Status: {inc.status}
                  </Popup>
                </CircleMarker>
              )
            })}

          {pickedLocation && (
            <CircleMarker
              center={[pickedLocation.lat, pickedLocation.lng]}
              radius={10}
              pathOptions={{ color: '#fff', weight: 3, fillColor: '#ef4444', fillOpacity: 1 }}
            >
              <Popup>Selected accident location ({pickedLocation.lat}, {pickedLocation.lng})</Popup>
            </CircleMarker>
          )}
        </MapContainer>

        <div className="map-chip">
          <span className="pulse-dot" />
          {activeRoute
            ? isFallback
              ? 'FALLBACK CORRIDOR ESTIMATE'
              : `OSRM ${activeRoute.route_phase === 'TO_HOSPITAL' ? 'HOSPITAL' : 'ACCIDENT'} ROUTE`
            : onSelectLocation
              ? 'CLICK MAP TO PIN LOCATION'
              : 'DEMO COORDINATES ACTIVE'}
        </div>

        <button
          type="button"
          className="map-tool"
          onClick={() => setShowLayers((v) => !v)}
        >
          <Layers size={15} />
          <span>Map layers</span>
        </button>

        {showLayers && (
          <div className="layer-popover">
            {Object.entries(layers).map(([key, enabled]) => (
              <label key={key} className="layer-toggle">
                <input type="checkbox" checked={enabled} onChange={() => toggleLayer(key)} />
                <span>{key.charAt(0).toUpperCase() + key.slice(1)}</span>
              </label>
            ))}
          </div>
        )}
      </div>

      {!compact && (
        <div className="map-footer">
          <span>
            <MapPin size={14} />{' '}
            {activeRoute
              ? `${activeRoute.route_phase === 'TO_HOSPITAL' ? 'Hospital corridor' : 'Dispatch corridor'} · ${activeRoute.distance_km} km · ~${activeRoute.eta_minutes} min`
              : 'Select or register an incident to calculate corridor route'}
          </span>
          <span>
            {isFallback ? (
              <span className="fallback-inline">
                <AlertTriangle size={13} /> OSRM unreachable — estimated fallback shown
              </span>
            ) : (
              <>
                <Crosshair size={14} /> Sample GPS & OpenStreetMap tiles
              </>
            )}
          </span>
        </div>
      )}
    </section>
  )
}
