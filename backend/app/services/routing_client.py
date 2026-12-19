"""Internal client for Member 3's routing/geospatial microservice."""
from __future__ import annotations

import httpx
from app.core.config import Settings
from app.models.domain import PoliceCheckpoint
from app.services.geospatial import MatchedCheckpoint
from app.services.osrm import RouteResult

def plan_route_with_service(
    settings: Settings,
    *, start_lat: float, start_lon: float, end_lat: float, end_lon: float,
    checkpoints: list[PoliceCheckpoint], corridor_width_meters: float,
) -> tuple[RouteResult, list[MatchedCheckpoint]] | None:
    """Use the dedicated routing service; return None to trigger local fallback."""
    if not settings.routing_service_url:
        return None
    request_checkpoints = []
    by_id = {}
    for cp in checkpoints:
        active_officers = [off for off in (cp.officers or []) if off.on_duty]
        if not cp.on_duty or not active_officers:
            continue
        officer = active_officers[0]
        by_id[cp.id] = cp
        request_checkpoints.append({
            "id": cp.id,
            "officer_name": officer.name,
            "checkpoint_name": cp.name,
            "longitude": cp.longitude,
            "latitude": cp.latitude,
            "on_duty": True,
            "assigned": True,
        })
    payload = {
        "origin": {"longitude": start_lon, "latitude": start_lat},
        "destination": {"longitude": end_lon, "latitude": end_lat},
        "profile": "driving",
        "include_steps": False,
        "corridor_width_meters": corridor_width_meters,
        "traffic_multiplier": 1.0,
        "checkpoints": request_checkpoints,
    }
    try:
        response = httpx.post(
            settings.routing_service_url.rstrip("/") + "/api/v1/routes/plan",
            json=payload, timeout=settings.routing_service_timeout_seconds,
        )
        response.raise_for_status()
        result = response.json()
        route = result["route"]
        geo_coords = route["geometry"]["coordinates"]
        if not isinstance(geo_coords, list) or len(geo_coords) < 2:
            return None
        # Main backend records use Leaflet-friendly [latitude, longitude].
        coords_lat_lon = [[float(pair[1]), float(pair[0])] for pair in geo_coords]
        duration = float(route.get("estimated_duration_seconds", route.get("duration_seconds", 0)))
        route_result = RouteResult(
            distance_meters=round(float(route["distance_meters"]), 1),
            duration_seconds=round(duration, 1),
            coordinates=coords_lat_lon,
            routing_source="OSRM",
            fallback_reason=None,
        )
        matches: list[MatchedCheckpoint] = []
        for item in result.get("police", {}).get("checkpoints", []):
            cp = by_id.get(item.get("checkpoint_id"))
            if cp is None:
                continue
            progress = min(max(float(item.get("route_progress_percent", 0)) / 100.0, 0.0), 1.0)
            matches.append(MatchedCheckpoint(
                checkpoint=cp,
                route_order=len(matches) + 1,
                distance_to_route_meters=float(item.get("distance_to_route_meters", 0)),
                chainage_meters=float(item.get("distance_along_route_meters", 0)),
                eta_minutes=round(max(progress * duration / 60.0, 0.5), 1),
            ))
        return route_result, matches
    except (httpx.HTTPError, KeyError, TypeError, ValueError):
        return None

def check_deviation_with_service(
    settings: Settings, *, current_lat: float, current_lon: float,
    route_coordinates_lat_lon: list[list[float]], threshold_meters: float,
) -> dict | None:
    if not settings.routing_service_url:
        return None
    payload = {
        "current_position": {"longitude": current_lon, "latitude": current_lat},
        "route_coordinates": [[float(lon), float(lat)] for lat, lon in route_coordinates_lat_lon],
        "threshold_meters": threshold_meters,
    }
    try:
        response = httpx.post(
            settings.routing_service_url.rstrip("/") + "/api/v1/routes/check-deviation",
            json=payload, timeout=settings.routing_service_timeout_seconds,
        )
        response.raise_for_status()
        return response.json()
    except (httpx.HTTPError, ValueError, TypeError):
        return None
