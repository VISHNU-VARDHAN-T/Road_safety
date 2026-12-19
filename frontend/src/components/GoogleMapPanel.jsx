import { useEffect, useMemo, useRef, useState } from 'react'
import { AlertTriangle, Crosshair, Layers, MapPin } from 'lucide-react'
import { VIJAYAWADA_CENTER } from '../lib/demoData'
import LeafletMapPanel from './LeafletMapPanel'

let googleMapsPromise

function loadGoogleMaps(apiKey) {
  if (window.google?.maps) return Promise.resolve(window.google.maps)
  if (googleMapsPromise) return googleMapsPromise

  googleMapsPromise = new Promise((resolve, reject) => {
    const existing = document.getElementById('resqcorridor-google-maps-script')
    if (existing) {
      existing.addEventListener('load', () => window.google?.maps ? resolve(window.google.maps) : reject(new Error('Google Maps did not initialise.')) , { once: true })
      existing.addEventListener('error', () => reject(new Error('Google Maps JavaScript API failed to load.')), { once: true })
      return
    }
    const script = document.createElement('script')
    script.id = 'resqcorridor-google-maps-script'
    script.src = `https://maps.googleapis.com/maps/api/js?key=${encodeURIComponent(apiKey)}&v=weekly`
    script.async = true
    script.defer = true
    script.onload = () => window.google?.maps ? resolve(window.google.maps) : reject(new Error('Google Maps did not initialise. Check API enablement and key restrictions.'))
    script.onerror = () => reject(new Error('Google Maps JavaScript API could not be downloaded.'))
    document.head.appendChild(script)
  }).catch((error) => {
    googleMapsPromise = null
    throw error
  })
  return googleMapsPromise
}

function makeInfoContent(title, lines) {
  const root = document.createElement('div')
  root.style.minWidth = '150px'
  const heading = document.createElement('strong')
  heading.textContent = title || 'Map item'
  root.appendChild(heading)
  for (const line of lines.filter(Boolean)) {
    const row = document.createElement('div')
    row.textContent = String(line)
    root.appendChild(row)
  }
  return root
}

function validPoint(lat, lng) {
  return Number.isFinite(Number(lat)) && Number.isFinite(Number(lng))
}

export default function GoogleMapPanel({
  title = 'Response map', subtitle = 'Demonstration coordinates · Vijayawada',
  incidents = [], selectedIncident = null, ambulances = [], hospitals = [], checkpoints = [],
  notifications = [], activeRoute = null, pickedLocation = null, onSelectLocation = null,
  height = 330, compact = false,
}) {
  const apiKey = import.meta.env.VITE_GOOGLE_MAPS_API_KEY?.trim()
  const mapElementRef = useRef(null)
  const mapRef = useRef(null)
  const overlaysRef = useRef([])
  const infoWindowRef = useRef(null)
  const [loadState, setLoadState] = useState('loading')
  const [error, setError] = useState('')
  const [showLayers, setShowLayers] = useState(false)
  const [layers, setLayers] = useState({ incidents: true, ambulances: true, hospitals: true, police: true, route: true })
  const toggleLayer = (key) => setLayers((current) => ({ ...current, [key]: !current[key] }))

  const center = useMemo(() => {
    if (pickedLocation) return { lat: Number(pickedLocation.lat), lng: Number(pickedLocation.lng) }
    if (selectedIncident) return { lat: Number(selectedIncident.latitude), lng: Number(selectedIncident.longitude) }
    if (incidents[0]) return { lat: Number(incidents[0].latitude), lng: Number(incidents[0].longitude) }
    return { lat: VIJAYAWADA_CENTER[0], lng: VIJAYAWADA_CENTER[1] }
  }, [pickedLocation?.lat, pickedLocation?.lng, selectedIncident?.latitude, selectedIncident?.longitude, incidents[0]?.latitude, incidents[0]?.longitude])

  useEffect(() => {
    let cancelled = false
    if (!apiKey) {
      setLoadState('error')
      setError('Google Maps API key is not configured. Showing the OpenStreetMap fallback.')
      return undefined
    }

    // Google Maps reports key/referrer/billing authentication failures through
    // this callback even when its JavaScript file itself downloads successfully.
    const previousAuthFailure = window.gm_authFailure
    const authFailureHandler = () => {
      setError('Google Maps rejected the API key, referrer, or billing configuration. Showing the OpenStreetMap fallback.')
      setLoadState('error')
      if (typeof previousAuthFailure === 'function') previousAuthFailure()
    }
    window.gm_authFailure = authFailureHandler

    loadGoogleMaps(apiKey).then((maps) => {
      if (cancelled || !mapElementRef.current) return
      mapRef.current = new maps.Map(mapElementRef.current, {
        center,
        zoom: 13,
        mapTypeControl: true,
        streetViewControl: false,
        fullscreenControl: true,
        clickableIcons: false,
        gestureHandling: 'cooperative',
        mapTypeId: maps.MapTypeId.ROADMAP,
      })
      infoWindowRef.current = new maps.InfoWindow()
      if (onSelectLocation) {
        mapRef.current.addListener('click', (event) => {
          if (event.latLng) onSelectLocation({ lat: Number(event.latLng.lat().toFixed(6)), lng: Number(event.latLng.lng().toFixed(6)) })
        })
      }
      setLoadState('ready')
    }).catch((err) => {
      if (!cancelled) {
        setError(err.message || 'Google Maps could not be loaded.')
        setLoadState('error')
      }
    })
    return () => {
      cancelled = true
      if (window.gm_authFailure === authFailureHandler) {
        if (previousAuthFailure) window.gm_authFailure = previousAuthFailure
        else delete window.gm_authFailure
      }
    }
  }, [apiKey])

  useEffect(() => {
    if (mapRef.current && loadState === 'ready') mapRef.current.panTo(center)
  }, [center, loadState])

  useEffect(() => {
    const map = mapRef.current
    if (!map || loadState !== 'ready' || !window.google?.maps) return undefined
    const maps = window.google.maps
    overlaysRef.current.forEach((overlay) => overlay.setMap(null))
    overlaysRef.current = []
    const addMarker = (item, color, radius, lines = []) => {
      if (!validPoint(item.latitude, item.longitude)) return
      const marker = new maps.Marker({
        map,
        position: { lat: Number(item.latitude), lng: Number(item.longitude) },
        title: item.title || item.name || item.id || '',
        icon: { path: maps.SymbolPath.CIRCLE, scale: radius, fillColor: color, fillOpacity: 1, strokeColor: '#ffffff', strokeWeight: 2.5 },
      })
      marker.addListener('click', () => infoWindowRef.current?.setContent(makeInfoContent(item.title || item.name || item.id, lines)))
      marker.addListener('click', () => infoWindowRef.current?.open({ map, anchor: marker }))
      overlaysRef.current.push(marker)
    }

    if (layers.route && activeRoute?.coordinates?.length >= 2) {
      const path = activeRoute.coordinates.map(([lat, lng]) => ({ lat: Number(lat), lng: Number(lng) })).filter((p) => validPoint(p.lat, p.lng))
      if (path.length >= 2) {
        const route = new maps.Polyline({
          map, path, geodesic: true, strokeColor: activeRoute.route_phase === 'TO_HOSPITAL' ? '#10b981' : '#2563eb',
          strokeOpacity: 0.92, strokeWeight: 5, icons: activeRoute.route_phase === 'TO_HOSPITAL' ? [] : [{ icon: { path: 'M 0,-1 0,1', strokeOpacity: 1, scale: 3 }, offset: '0', repeat: '18px' }],
        })
        overlaysRef.current.push(route)
      }
    }
    if (layers.hospitals) hospitals.forEach((h) => addMarker({ ...h, title: h.name }, '#7c3aed', 7, [h.emergency_facilities, h.availability_status]))
    if (layers.police) {
      const notificationByCheckpoint = new Map()
      notifications.forEach((n) => { if (!activeRoute || n.route_phase === activeRoute.route_phase) notificationByCheckpoint.set(n.checkpoint_id, n) })
      checkpoints.forEach((cp) => {
        const matched = notificationByCheckpoint.get(cp.id)
        addMarker({ latitude: cp.latitude, longitude: cp.longitude, title: `${cp.id} · ${cp.name}` }, matched?.status === 'Cleared' ? '#16a34a' : '#e79a26', matched ? 9 : 7,
          [cp.corridor_area, matched ? `Corridor #${matched.route_order} · ${matched.status} · ETA ${matched.eta_minutes} min` : (cp.on_duty ? 'On duty (standby)' : 'Off duty')])
      })
    }
    if (layers.ambulances) ambulances.forEach((unit) => addMarker({ latitude: unit.latitude, longitude: unit.longitude, title: `${unit.unit_name} (${unit.id})` }, unit.status !== 'Available' ? '#2563eb' : '#0f9f83', 8,
      [`Type: ${unit.ambulance_type}`, `Driver: ${unit.driver_name}`, `Status: ${unit.status}`]))
    if (layers.incidents) incidents.forEach((inc) => addMarker({ latitude: inc.latitude, longitude: inc.longitude, title: `${inc.id} · ${inc.incident_type}` }, inc.status === 'Completed' ? '#64748b' : '#ef4444', selectedIncident?.id === inc.id ? 11 : 9,
      [inc.location_name, `Severity: ${inc.severity}`, `Status: ${inc.status}`]))
    if (pickedLocation) addMarker({ latitude: pickedLocation.lat, longitude: pickedLocation.lng, title: 'Selected accident location' }, '#ef4444', 11, [`${pickedLocation.lat}, ${pickedLocation.lng}`])

    return () => {
      overlaysRef.current.forEach((overlay) => overlay.setMap(null))
      overlaysRef.current = []
    }
  }, [loadState, incidents, selectedIncident?.id, ambulances, hospitals, checkpoints, notifications, activeRoute, pickedLocation, layers])

  const isFallback = activeRoute?.routing_source === 'FALLBACK_ESTIMATE'
  if (loadState === 'error') {
    return (
      <>
        <div className="map-provider-fallback-note" role="status"><AlertTriangle size={14} /> {error} The application is continuing with OpenStreetMap.</div>
        <LeafletMapPanel {...{ title, subtitle, incidents, selectedIncident, ambulances, hospitals, checkpoints, notifications, activeRoute, pickedLocation, onSelectLocation, height, compact }} />
      </>
    )
  }
  return (
    <section className="panel map-panel">
      {!compact && <div className="panel-heading map-heading"><div><div className="eyebrow">LIVE OPERATIONS · GOOGLE MAPS</div><h2>{title}</h2><p>{subtitle}</p></div><div className="map-legend"><span><i className="legend-dot red" /> Incident</span><span><i className="legend-dot blue" /> Ambulance</span><span><i className="legend-dot amber" /> Police</span><span><i className="legend-dot green" /> Hospital route</span></div></div>}
      <div className="map-wrap google-map-wrap" style={{ height }}>
        <div ref={mapElementRef} className="google-map-canvas" aria-label="Google Maps live response map" />
        {loadState !== 'ready' && <div className="google-map-loading"><span>{loadState === 'loading' ? 'Loading Google Maps…' : 'Google Maps unavailable'}</span></div>}
        <div className="map-chip"><span className="pulse-dot" />{loadState === 'ready' ? (activeRoute ? (isFallback ? 'FALLBACK CORRIDOR ESTIMATE' : `LIVE ${activeRoute.route_phase === 'TO_HOSPITAL' ? 'HOSPITAL' : 'ACCIDENT'} ROUTE`) : onSelectLocation ? 'CLICK MAP TO PIN LOCATION' : 'LIVE MAP · VIJAYAWADA DEMO') : 'MAP PROVIDER FALLBACK'}</div>
        <button type="button" className="map-tool" onClick={() => setShowLayers((value) => !value)}><Layers size={15} /><span>Map layers</span></button>
        {showLayers && <div className="layer-popover">{Object.entries(layers).map(([key, enabled]) => <label key={key} className="layer-toggle"><input type="checkbox" checked={enabled} onChange={() => toggleLayer(key)} /><span>{key.charAt(0).toUpperCase() + key.slice(1)}</span></label>)}</div>}
        {error && <div className="google-map-error"><AlertTriangle size={14} />{error}</div>}
      </div>
      {!compact && <div className="map-footer"><span><MapPin size={14} />{activeRoute ? `${activeRoute.route_phase === 'TO_HOSPITAL' ? 'Hospital corridor' : 'Dispatch corridor'} · ${activeRoute.distance_km} km · ~${activeRoute.eta_minutes} min` : 'Select or register an incident to calculate corridor route'}</span><span>{isFallback ? <span className="fallback-inline"><AlertTriangle size={13} />OSRM unreachable — estimated fallback shown</span> : <><Crosshair size={14} /> Google Maps · browser GPS telemetry when enabled</>}</span></div>}
    </section>
  )
}
