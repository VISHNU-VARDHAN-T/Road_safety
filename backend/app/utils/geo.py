import math


def haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two WGS84 coordinates in meters."""
    radius_m = 6371000.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return radius_m * c


def interpolate_line_lat_lon(
    start_lat: float, start_lon: float, end_lat: float, end_lon: float, steps: int = 10
) -> list[list[float]]:
    """Build an interpolated polyline in [lat, lon] order for fallback corridor visualization."""
    points: list[list[float]] = []
    for idx in range(steps + 1):
        t = idx / steps
        lat = start_lat + (end_lat - start_lat) * t
        lon = start_lon + (end_lon - start_lon) * t
        points.append([round(lat, 6), round(lon, 6)])
    return points
