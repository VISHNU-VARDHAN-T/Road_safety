from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=80)
    password: str = Field(..., min_length=3, max_length=128)


class UserProfile(BaseModel):
    id: int
    username: str
    full_name: str
    role: Literal["DISPATCHER", "AMBULANCE", "POLICE"]
    ambulance_id: str | None = None
    police_officer_id: str | None = None
    checkpoint_id: str | None = None
    checkpoint_name: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserProfile


class IncidentCreate(BaseModel):
    incident_type: str = Field(..., min_length=2, max_length=80)
    severity: Literal["Critical", "High", "Medium", "Low"]
    priority: Literal["Immediate", "Urgent", "Routine"]
    location_name: str = Field(..., min_length=2, max_length=255)
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    report_source: Literal["108", "112"] = "108"
    description: str = Field(default="", max_length=2000)
    reported_at: datetime | None = None


class IncidentStatusUpdate(BaseModel):
    status: Literal[
        "Reported",
        "Assigned",
        "En route to accident",
        "Arrived at accident",
        "Patient onboard",
        "En route to hospital",
        "Arrived at hospital",
        "Completed",
    ]


class RouteResponse(BaseModel):
    id: int
    dispatch_id: str
    route_phase: Literal["TO_ACCIDENT", "TO_HOSPITAL"]
    is_active: bool
    distance_meters: float
    duration_seconds: float
    distance_km: float
    eta_minutes: float
    routing_source: Literal["OSRM", "FALLBACK_ESTIMATE"]
    fallback_reason: str | None = None
    coordinates: list[list[float]]
    created_at: datetime


class PoliceNotificationResponse(BaseModel):
    id: str
    dispatch_id: str
    incident_id: str
    ambulance_id: str
    ambulance_unit: str | None = None
    checkpoint_id: str
    checkpoint_name: str
    corridor_area: str
    checkpoint_latitude: float
    checkpoint_longitude: float
    officer_id: str
    officer_name: str
    route_id: int
    route_phase: Literal["TO_ACCIDENT", "TO_HOSPITAL"]
    route_order: int
    distance_to_route_meters: float
    route_direction: str
    eta_minutes: float
    incident_location: str | None = None
    hospital_destination: str | None = None
    status: Literal["Pending", "Acknowledged", "Clearing", "Cleared", "Unable to clear"]
    acknowledged_at: datetime | None = None
    clearing_started_at: datetime | None = None
    cleared_at: datetime | None = None
    ambulance_latitude: float | None = None
    ambulance_longitude: float | None = None
    incident_latitude: float | None = None
    incident_longitude: float | None = None
    route_coordinates: list[list[float]] = Field(default_factory=list)
    created_at: datetime


class PoliceNotificationStatusUpdate(BaseModel):
    status: Literal["Acknowledged", "Clearing", "Cleared", "Unable to clear"]


class DispatchSummary(BaseModel):
    id: str
    incident_id: str
    ambulance_id: str
    hospital_id: str | None = None
    hospital_name: str | None = None
    response_stage: str
    recommendation_reason: str
    assigned_at: datetime
    arrived_at_scene_at: datetime | None = None
    patient_onboard_at: datetime | None = None
    arrived_at_hospital_at: datetime | None = None
    completed_at: datetime | None = None
    active_route: RouteResponse | None = None
    routes: list[RouteResponse] = []
    police_notifications: list[PoliceNotificationResponse] = []


class IncidentResponse(BaseModel):
    id: str
    incident_type: str
    severity: str
    priority: str
    location_name: str
    latitude: float
    longitude: float
    report_source: str
    description: str
    reported_at: datetime
    status: str
    created_at: datetime
    updated_at: datetime
    active_dispatch: DispatchSummary | None = None


class AmbulanceResponse(BaseModel):
    id: str
    unit_name: str
    ambulance_type: Literal["ALS", "BLS"]
    status: str
    driver_name: str
    driver_phone: str
    latitude: float
    longitude: float
    is_demo_data: bool
    updated_at: datetime


class AmbulanceStatusUpdate(BaseModel):
    status: Literal[
        "Assigned",
        "En route to accident",
        "Arrived at accident",
        "Patient onboard",
        "En route to hospital",
        "Arrived at hospital",
        "Completed",
    ]
    hospital_id: str | None = None


class AmbulanceRecommendationItem(BaseModel):
    ambulance_id: str
    unit_name: str
    ambulance_type: Literal["ALS", "BLS"]
    status: str
    driver_name: str
    driver_phone: str
    latitude: float
    longitude: float
    distance_km: float
    eta_minutes: float
    routing_source: Literal["OSRM", "FALLBACK_ESTIMATE"]
    fallback_reason: str | None = None
    score: float
    recommended: bool
    recommendation_reason: str


class AssignAmbulanceRequest(BaseModel):
    ambulance_id: str
    recommendation_reason: str | None = None


class HospitalResponse(BaseModel):
    id: str
    name: str
    address: str
    latitude: float
    longitude: float
    emergency_facilities: str
    trauma_capable: bool
    icu_beds_demo: int
    availability_status: str
    is_demo_data: bool


class HospitalRecommendationItem(BaseModel):
    hospital_id: str
    name: str
    address: str
    latitude: float
    longitude: float
    emergency_facilities: str
    trauma_capable: bool
    icu_beds_demo: int
    availability_status: str
    is_demo_data: bool
    distance_km: float
    eta_minutes: float
    routing_source: Literal["OSRM", "FALLBACK_ESTIMATE"]
    fallback_reason: str | None = None
    recommended: bool
    recommendation_reason: str


class AssignHospitalRequest(BaseModel):
    hospital_id: str


class DashboardMetricsResponse(BaseModel):
    total_active_incidents: int
    total_incidents: int
    completed_incidents: int
    available_ambulances: int
    assigned_ambulances: int
    total_ambulances: int
    police_officers_notified: int
    pending_police_acknowledgements: int
    average_dispatch_response_seconds: float | None = None
    average_dispatch_response_formatted: str
    demo_notice: str


class AmbulanceLocationUpdate(BaseModel):
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    accuracy_meters: float | None = Field(default=None, ge=0, le=10000)
    heading_degrees: float | None = Field(default=None, ge=0, lt=360)
    speed_meters_per_second: float | None = Field(default=None, ge=0, le=200)
    recorded_at: datetime | None = None
    source: Literal["browser-gps", "simulated-gps", "manual"] = "browser-gps"


class Member4AmbulanceStageUpdate(BaseModel):
    status: Literal[
        "ASSIGNED", "EN_ROUTE_TO_SCENE", "ARRIVED_AT_SCENE",
        "PATIENT_ONBOARD", "EN_ROUTE_TO_HOSPITAL", "ARRIVED_AT_HOSPITAL", "COMPLETED"
    ]
    hospital_id: str | None = None


class Member4PoliceStatusUpdate(BaseModel):
    status: Literal["ACKNOWLEDGED", "CLEARING", "CLEARED", "UNABLE_TO_CLEAR"]
