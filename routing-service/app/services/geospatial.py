from pyproj import CRS, Transformer
from shapely.geometry import LineString, Point
from shapely.ops import transform

from app.schemas import PoliceCheckpoint

def _local_transformer(route_coordinates: list[list[float]]) -> Transformer:
    lons = [float(pair[0]) for pair in route_coordinates]
    lats = [float(pair[1]) for pair in route_coordinates]
    crs = CRS.from_proj4(
        f"+proj=aeqd +lat_0={sum(lats)/len(lats):.7f} "
        f"+lon_0={sum(lons)/len(lons):.7f} +datum=WGS84 +units=m +no_defs"
    )
    return Transformer.from_crs(CRS.from_epsg(4326), crs, always_xy=True)

def match_checkpoints_to_route(
    route_coordinates: list[list[float]],
    checkpoints: list[PoliceCheckpoint],
    corridor_width_meters: float,
) -> list[dict]:
    """Match assigned, on-duty checkpoints to route geometry and order by progress.

    Coordinates are GeoJSON [longitude, latitude]. A local azimuthal-equidistant
    projection keeps distance calculations in metres and is suitable for the
    city-scale Vijayawada demonstration area.
    """
    if len(route_coordinates) < 2:
        raise ValueError("route_coordinates must contain at least two coordinate pairs")

    transformer = _local_transformer(route_coordinates)
    projected_route = [transformer.transform(float(p[0]), float(p[1])) for p in route_coordinates]
    route_m = LineString(projected_route)
    if route_m.is_empty or route_m.length <= 0:
        raise ValueError("route geometry is empty or has zero length")

    matches: list[dict] = []
    seen_ids: set[str] = set()
    for checkpoint in checkpoints:
        if not checkpoint.on_duty or not checkpoint.assigned or checkpoint.id in seen_ids:
            continue
        point = Point(transformer.transform(checkpoint.longitude, checkpoint.latitude))
        distance_to_route = float(route_m.distance(point))
        if distance_to_route <= corridor_width_meters:
            along_route = float(route_m.project(point))
            seen_ids.add(checkpoint.id)
            matches.append({
                "checkpoint_id": checkpoint.id,
                "checkpoint_name": checkpoint.checkpoint_name,
                "officer_name": checkpoint.officer_name,
                "longitude": checkpoint.longitude,
                "latitude": checkpoint.latitude,
                "distance_to_route_meters": round(distance_to_route, 2),
                "distance_along_route_meters": round(along_route, 2),
                "route_progress_percent": round((along_route / route_m.length) * 100, 2),
            })
    matches.sort(key=lambda item: item["distance_along_route_meters"])
    return matches

def analyse_route_deviation(
    route_coordinates: list[list[float]],
    current_longitude: float,
    current_latitude: float,
    threshold_meters: float,
) -> dict:
    """Measure the current position's perpendicular distance from a planned route."""
    if len(route_coordinates) < 2:
        raise ValueError("route_coordinates must contain at least two coordinate pairs")
    transformer = _local_transformer(route_coordinates)
    projected_route = [transformer.transform(float(p[0]), float(p[1])) for p in route_coordinates]
    route_m = LineString(projected_route)
    if route_m.is_empty or route_m.length <= 0:
        raise ValueError("route geometry is empty or has zero length")
    current = Point(transformer.transform(current_longitude, current_latitude))
    distance = float(route_m.distance(current))
    chainage = float(route_m.project(current))
    progress = min(max(chainage / route_m.length, 0.0), 1.0) * 100.0
    return {
        "off_route": distance > threshold_meters,
        "distance_to_route_meters": round(distance, 2),
        "threshold_meters": round(threshold_meters, 2),
        "route_progress_percent": round(progress, 2),
        "route_length_meters": round(route_m.length, 2),
        "measurement_crs": "local_AEQD",
    }
