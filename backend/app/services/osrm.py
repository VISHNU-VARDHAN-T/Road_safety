from dataclasses import dataclass
import httpx

from app.core.config import get_settings
from app.utils.geo import haversine_meters, interpolate_line_lat_lon


@dataclass
class RouteResult:
    distance_meters: float
    duration_seconds: float
    coordinates: list[list[float]]  # [[lat, lon], ...]
    routing_source: str  # "OSRM" or "FALLBACK_ESTIMATE"
    fallback_reason: str | None = None


def _build_fallback_route(
    start_lat: float,
    start_lon: float,
    end_lat: float,
    end_lon: float,
    reason: str,
) -> RouteResult:
    # Multiply straight-line distance by urban road winding factor so we do not present raw straight-line distance as road distance.
    straight_m = haversine_meters(start_lat, start_lon, end_lat, end_lon)
    estimated_road_m = max(straight_m * 1.28, 250.0)
    # Assume 32 km/h (8.89 m/s) urban emergency corridor fallback speed
    estimated_duration_s = max(estimated_road_m / 8.89, 60.0)
    coords = interpolate_line_lat_lon(start_lat, start_lon, end_lat, end_lon, steps=12)
    return RouteResult(
        distance_meters=round(estimated_road_m, 1),
        duration_seconds=round(estimated_duration_s, 1),
        coordinates=coords,
        routing_source="FALLBACK_ESTIMATE",
        fallback_reason=reason,
    )


def calculate_route(
    start_lat: float,
    start_lon: float,
    end_lat: float,
    end_lon: float,
    allow_network: bool = True,
) -> RouteResult:
    """
    Calculate a driving route via OSRM using longitude,latitude order.
    Falls back cleanly with an explicit FALLBACK_ESTIMATE label if OSRM is unavailable.
    """
    settings = get_settings()
    base_url = settings.osrm_base_url.rstrip("/")

    if not allow_network or not base_url:
        return _build_fallback_route(
            start_lat,
            start_lon,
            end_lat,
            end_lon,
            "Live OSRM routing disabled or not configured; using clearly labelled fallback estimate.",
        )

    # OSRM strictly expects {lon},{lat};{lon},{lat}
    url = (
        f"{base_url}/route/v1/driving/"
        f"{start_lon:.6f},{start_lat:.6f};{end_lon:.6f},{end_lat:.6f}"
        "?overview=full&geometries=geojson"
    )
    try:
        with httpx.Client(timeout=settings.osrm_timeout_seconds) as client:
            response = client.get(url)
            response.raise_for_status()
            payload = response.json()

        routes = payload.get("routes") or []
        if payload.get("code") != "Ok" or not routes:
            return _build_fallback_route(
                start_lat,
                start_lon,
                end_lat,
                end_lon,
                f"OSRM returned no valid route ({payload.get('code', 'unknown')}); using fallback estimate.",
            )

        best = routes[0]
        raw_coords = best.get("geometry", {}).get("coordinates") or []
        if len(raw_coords) < 2:
            return _build_fallback_route(
                start_lat,
                start_lon,
                end_lat,
                end_lon,
                "OSRM geometry contained fewer than 2 coordinates; using fallback estimate.",
            )

        # Convert OSRM GeoJSON [lon, lat] to Leaflet [lat, lon]
        coords_lat_lon = [[round(float(c[1]), 6), round(float(c[0]), 6)] for c in raw_coords]
        return RouteResult(
            distance_meters=round(float(best["distance"]), 1),
            duration_seconds=round(float(best["duration"]), 1),
            coordinates=coords_lat_lon,
            routing_source="OSRM",
            fallback_reason=None,
        )
    except Exception as exc:
        return _build_fallback_route(
            start_lat,
            start_lon,
            end_lat,
            end_lon,
            f"Live OSRM routing unavailable ({type(exc).__name__}); using estimated corridor fallback.",
        )
