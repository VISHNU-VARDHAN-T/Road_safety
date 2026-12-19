import GoogleMapPanel from './GoogleMapPanel'
import LeafletMapPanel from './LeafletMapPanel'

export default function MapPanel(props) {
  const googleMapsKey = import.meta.env.VITE_GOOGLE_MAPS_API_KEY?.trim()
  if (googleMapsKey) return <GoogleMapPanel {...props} />
  return <LeafletMapPanel {...props} />
}
