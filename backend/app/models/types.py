from geoalchemy2 import Geometry
from geoalchemy2.elements import WKTElement
from sqlalchemy import Text
from sqlalchemy.types import TypeDecorator


class SpatialGeometry(TypeDecorator):
    """Stores native PostGIS Geometry(srid=4326) on PostgreSQL and WKT text on SQLite."""

    # This TypeDecorator delegates its PostgreSQL implementation to GeoAlchemy2 Geometry,
    # but GeoAlchemy2 inspects the outer wrapper during table DDL. Disable its automatic
    # index hook for this wrapper; the Alembic migration creates explicit GiST indexes.
    spatial_index = False

    impl = Text
    cache_ok = True

    def __init__(self, geometry_type: str = "POINT", srid: int = 4326):
        super().__init__()
        self.geometry_type = geometry_type
        self.srid = srid

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(Geometry(geometry_type=self.geometry_type, srid=self.srid))
        return dialect.type_descriptor(Text())

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if dialect.name == "postgresql":
            if isinstance(value, WKTElement):
                return value
            return WKTElement(str(value), srid=self.srid)
        if isinstance(value, WKTElement):
            return value.desc
        return str(value)

    def process_result_value(self, value, dialect):
        return value


def point_wkt(lat: float, lon: float) -> str:
    return f"POINT({lon:.6f} {lat:.6f})"


def linestring_wkt(coords_lat_lon: list[list[float]]) -> str | None:
    if not coords_lat_lon or len(coords_lat_lon) < 2:
        return None
    pairs = ", ".join(f"{lon:.6f} {lat:.6f}" for lat, lon in coords_lat_lon)
    return f"LINESTRING({pairs})"
