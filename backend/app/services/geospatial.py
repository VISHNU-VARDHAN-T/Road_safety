from dataclasses import dataclass
from pyproj import CRS, Transformer
from shapely.geometry import LineString, Point

from app.core.config import get_settings
from app.models.domain import PoliceCheckpoint


@dataclass
class MatchedCheckpoint:
    checkpoint: PoliceCheckpoint
    route_order: int
    distance_to_route_meters: float
    chainage_meters: float
    eta_minutes: float


def _metric_transformer(route_coords_lat_lon: list[list[float]]) -> Transformer:
    """
    Build a local Azimuthal Equidistant metric CRS centered at the route centroid
    so Shapely buffer/distance/project operations operate in true meters rather than degrees.
    """
    avg_lat = sum(pt[0] for pt in route_coords_lat_lon) / len(route_coords_lat_lon)
    avg_lon = sum(pt[1] for pt in route_coords_lat_lon) / len(route_coords_lat_lon)
    local_metric_crs = CRS.from_proj4(
        f"+proj=aeqd +lat_0={avg_lat:.6f} +lon_0={avg_lon:.6f} +datum=WGS84 +units=m +no_defs"
    )
    return Transformer.from_crs(CRS.from_epsg(4326), local_metric_crs, always_xy=True)


def match_checkpoints_along_route(
    route_coords_lat_lon: list[list[float]],
    total_duration_seconds: float,
    checkpoints: list[PoliceCheckpoint],
    corridor_radius_meters: float | None = None,
) -> list[MatchedCheckpoint]:
    """
    Identify on-duty police checkpoints inside the projected metric emergency route corridor
    and return them sorted in the exact order the ambulance encounters them along the route.
    """
    if len(route_coords_lat_lon) < 2 or not checkpoints:
        return []

    settings = get_settings()
    radius_m = corridor_radius_meters if corridor_radius_meters is not None else settings.corridor_radius_meters

    transformer = _metric_transformer(route_coords_lat_lon)
    projected_coords = [transformer.transform(lon, lat) for lat, lon in route_coords_lat_lon]
    route_line = LineString(projected_coords)
    total_length_m = max(route_line.length, 1.0)
    corridor_polygon = route_line.buffer(radius_m)

    candidates: list[tuple[float, float, PoliceCheckpoint]] = []
    for cp in checkpoints:
        if not cp.on_duty:
            continue
        # Require at least one on-duty officer assigned to this checkpoint
        has_on_duty_officer = any(officer.on_duty for officer in (cp.officers or []))
        if not has_on_duty_officer:
            continue

        x, y = transformer.transform(cp.longitude, cp.latitude)
        cp_point = Point(x, y)
        if corridor_polygon.intersects(cp_point):
            dist_m = route_line.distance(cp_point)
            chainage_m = route_line.project(cp_point)
            candidates.append((chainage_m, dist_m, cp))

    candidates.sort(key=lambda item: (item[0], item[1]))

    total_duration_min = max(total_duration_seconds / 60.0, 1.0)
    matched: list[MatchedCheckpoint] = []
    for idx, (chainage_m, dist_m, cp) in enumerate(candidates, start=1):
        fraction = min(max(chainage_m / total_length_m, 0.0), 1.0)
        eta_min = round(max(fraction * total_duration_min, 0.5), 1)
        matched.append(
            MatchedCheckpoint(
                checkpoint=cp,
                route_order=idx,
                distance_to_route_meters=round(dist_m, 1),
                chainage_meters=round(chainage_m, 1),
                eta_minutes=eta_min,
            )
        )
    return matched
