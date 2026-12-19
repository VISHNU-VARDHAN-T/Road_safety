import { routeCoordinates } from './demoData'

/** Browser GPS: requires HTTPS or localhost and user permission. */
export function startBrowserGps(onPosition, onError) {
  if (!navigator.geolocation) {
    onError?.(new Error('This browser does not support geolocation.'))
    return () => {}
  }
  const watchId = navigator.geolocation.watchPosition(
    (position) => onPosition({
      latitude: position.coords.latitude,
      longitude: position.coords.longitude,
      accuracyMeters: position.coords.accuracy,
      headingDegrees: position.coords.heading,
      speedMetersPerSecond: position.coords.speed,
      recordedAt: new Date(position.timestamp).toISOString(),
      source: 'browser-gps',
    }),
    (error) => {
      onError?.(error)
      if (watchId !== undefined) navigator.geolocation.clearWatch(watchId)
    },
    { enableHighAccuracy: true, maximumAge: 3000, timeout: 10000 },
  )
  return () => navigator.geolocation.clearWatch(watchId)
}

/** Deterministic location playback for a repeatable hackathon demonstration. */
export function startDemoGps(onPosition, intervalMs = 3000) {
  const path = routeCoordinates.map(([latitude, longitude]) => ({ latitude, longitude }))
  let index = 0
  const emit = () => {
    const point = path[index % path.length]
    onPosition({
      ...point,
      accuracyMeters: 8,
      headingDegrees: 90,
      speedMetersPerSecond: 8.5,
      recordedAt: new Date().toISOString(),
      source: 'simulated-gps',
    })
    index += 1
  }
  emit()
  const timer = window.setInterval(emit, intervalMs)
  return () => window.clearInterval(timer)
}
