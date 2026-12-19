import httpx
from fastapi import HTTPException

from app.config import Settings
from app.schemas import GeoPoint


async def calculate_osrm_route(
    settings: Settings,
    origin: GeoPoint,
    destination: GeoPoint,
    profile: str,
    include_steps: bool = True,
) -> dict:
    """Fetch a route from OSRM. OSRM expects longitude,latitude coordinate pairs."""
    coordinates = (
        f"{origin.longitude},{origin.latitude};"
        f"{destination.longitude},{destination.latitude}"
    )
    url = (
        f"{settings.osrm_base_url.rstrip('/')}/route/v1/{profile}/{coordinates}"
    )
    params = {
        "overview": "full",
        "geometries": "geojson",
        "steps": "true" if include_steps else "false",
        "alternatives": "false",
    }

    try:
        async with httpx.AsyncClient(timeout=settings.osrm_timeout_seconds) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            payload = response.json()
    except (httpx.TimeoutException, httpx.ConnectError) as exc:
        raise HTTPException(status_code=502, detail=f"OSRM routing service is unavailable: {exc.__class__.__name__}") from exc
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=502, detail=f"OSRM returned HTTP {exc.response.status_code}") from exc
    except ValueError as exc:
        raise HTTPException(status_code=502, detail="OSRM returned invalid JSON") from exc

    if payload.get("code") != "Ok" or not payload.get("routes"):
        message = payload.get("message") or payload.get("code") or "No route found"
        raise HTTPException(status_code=422, detail=f"Unable to calculate route: {message}")

    route = payload["routes"][0]
    geometry = route.get("geometry", {})
    coordinates_out = geometry.get("coordinates", [])
    if len(coordinates_out) < 2:
        raise HTTPException(status_code=502, detail="OSRM returned route geometry with insufficient coordinates")

    steps: list[dict] = []
    for leg in route.get("legs", []):
        for step in leg.get("steps", []):
            maneuver = step.get("maneuver", {})
            steps.append({
                "instruction": step.get("name") or maneuver.get("type", "Continue"),
                "distance_meters": step.get("distance", 0),
                "duration_seconds": step.get("duration", 0),
                "maneuver_type": maneuver.get("type"),
                "location": maneuver.get("location"),
            })

    return {
        "distance_meters": route.get("distance", 0),
        "duration_seconds": route.get("duration", 0),
        "geometry": {"type": "LineString", "coordinates": coordinates_out},
        "steps": steps,
        "source": "OSRM / OpenStreetMap road network",
        "traffic_aware": False,
    }
