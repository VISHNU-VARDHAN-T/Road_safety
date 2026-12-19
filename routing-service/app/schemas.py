from pydantic import BaseModel, Field, ConfigDict


class GeoPoint(BaseModel):
    """WGS84 location. Coordinates are sent as named longitude/latitude fields."""
    longitude: float = Field(ge=-180, le=180)
    latitude: float = Field(ge=-90, le=90)


class PoliceCheckpoint(BaseModel):
    id: str = Field(min_length=1, max_length=80)
    officer_name: str = Field(default="", max_length=120)
    checkpoint_name: str = Field(default="", max_length=160)
    longitude: float = Field(ge=-180, le=180)
    latitude: float = Field(ge=-90, le=90)
    on_duty: bool = True
    assigned: bool = True


class RouteRequest(BaseModel):
    origin: GeoPoint
    destination: GeoPoint
    profile: str = Field(default="driving", pattern="^(driving|cycling|walking)$")
    include_steps: bool = True


class PoliceMatchRequest(BaseModel):
    # GeoJSON coordinate order: [longitude, latitude].
    route_coordinates: list[list[float]] = Field(min_length=2)
    checkpoints: list[PoliceCheckpoint] = Field(default_factory=list)
    corridor_width_meters: float | None = Field(default=None, gt=0, le=2000)


class RoutePlanRequest(RouteRequest):
    checkpoints: list[PoliceCheckpoint] = Field(default_factory=list)
    corridor_width_meters: float | None = Field(default=None, gt=0, le=2000)
    traffic_multiplier: float = Field(default=1.0, ge=0.5, le=5.0)


class EtaSimulationRequest(BaseModel):
    base_duration_seconds: float = Field(gt=0)
    samples: int = Field(default=1000, ge=100, le=20000)
    mean_delay_percent: float = Field(default=10.0, ge=0, le=300)
    std_delay_percent: float = Field(default=8.0, ge=0, le=150)
    random_seed: int | None = None


class EtaSimulationResponse(BaseModel):
    samples: int
    base_duration_seconds: float
    mean_seconds: float
    median_seconds: float
    p90_seconds: float
    p95_seconds: float
    note: str


class RouteDeviationRequest(BaseModel):
    """Current ambulance position against a stored GeoJSON route."""
    current_position: GeoPoint
    # GeoJSON coordinate order: [longitude, latitude].
    route_coordinates: list[list[float]] = Field(min_length=2)
    threshold_meters: float = Field(default=100.0, gt=0, le=2000)
