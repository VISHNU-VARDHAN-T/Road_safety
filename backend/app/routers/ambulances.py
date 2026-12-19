from datetime import datetime, timezone

import httpx
from fastapi import APIRouter, Depends, HTTPException, status, Response
from pyproj import CRS, Transformer
from shapely.geometry import LineString, Point
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.security import get_current_user, require_roles
from app.database import get_db
from app.models.domain import (
    Ambulance, DispatchRecord, PoliceNotification, RouteRecord, User,
)
from app.models.types import point_wkt
from app.schemas.api import (
    AmbulanceResponse, AmbulanceStatusUpdate, AmbulanceLocationUpdate,
    Member4AmbulanceStageUpdate,
)
from app.services.coordination import (
    apply_ambulance_stage_transition, create_route_and_notifications,
    serialize_dispatch, serialize_police_notification, serialize_route,
)
from app.services.routing_client import check_deviation_with_service
from app.services.audit import record_audit_log
from app.websocket.manager import ws_manager

router = APIRouter(prefix="/ambulances", tags=["Ambulances"])

def _assert_ambulance_access(current_user: User, ambulance_id: str) -> None:
    if current_user.role == "AMBULANCE" and current_user.ambulance_id != ambulance_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Ambulance personnel can only access their own unit.")

def _local_route_deviation(route_coordinates_lat_lon: list[list[float]], lat: float, lon: float, threshold: float) -> dict:
    if len(route_coordinates_lat_lon) < 2:
        return {"off_route": False, "distance_to_route_meters": None, "threshold_meters": threshold}
    avg_lat = sum(p[0] for p in route_coordinates_lat_lon) / len(route_coordinates_lat_lon)
    avg_lon = sum(p[1] for p in route_coordinates_lat_lon) / len(route_coordinates_lat_lon)
    crs = CRS.from_proj4(f"+proj=aeqd +lat_0={avg_lat:.7f} +lon_0={avg_lon:.7f} +datum=WGS84 +units=m +no_defs")
    tx = Transformer.from_crs(CRS.from_epsg(4326), crs, always_xy=True)
    line = LineString([tx.transform(p[1], p[0]) for p in route_coordinates_lat_lon])
    point = Point(tx.transform(lon, lat))
    distance = float(line.distance(point))
    return {"off_route": distance > threshold, "distance_to_route_meters": round(distance, 2), "threshold_meters": threshold}

@router.get("", response_model=list[AmbulanceResponse])
def list_ambulances(db: Session = Depends(get_db), _current_user: User = Depends(get_current_user)):
    return db.query(Ambulance).order_by(Ambulance.id.asc()).all()

@router.get("/{ambulance_id}", response_model=AmbulanceResponse)
def get_ambulance(ambulance_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _assert_ambulance_access(current_user, ambulance_id)
    amb = db.query(Ambulance).filter(Ambulance.id == ambulance_id).first()
    if not amb:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Ambulance '{ambulance_id}' not found")
    return amb

@router.get("/{ambulance_id}/assignments/active")
def get_active_assignment(
    ambulance_id: str, response: Response, db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("AMBULANCE", "DISPATCHER")),
):
    _assert_ambulance_access(current_user, ambulance_id)
    dispatch = (db.query(DispatchRecord)
        .options(joinedload(DispatchRecord.incident), joinedload(DispatchRecord.hospital), joinedload(DispatchRecord.routes))
        .filter(DispatchRecord.ambulance_id == ambulance_id, DispatchRecord.response_stage != "Completed")
        .order_by(DispatchRecord.assigned_at.desc()).first())
    if not dispatch:
        response.status_code = status.HTTP_204_NO_CONTENT
        return None
    route = next((r for r in dispatch.routes if r.is_active), None)
    status_map = {
        "Assigned": "ASSIGNED", "En route to accident": "EN_ROUTE_TO_SCENE",
        "Arrived at accident": "ARRIVED_AT_SCENE", "Patient onboard": "PATIENT_ONBOARD",
        "En route to hospital": "EN_ROUTE_TO_HOSPITAL", "Arrived at hospital": "ARRIVED_AT_HOSPITAL",
        "Completed": "COMPLETED",
    }
    return {
        "assignmentId": dispatch.id, "incidentId": dispatch.incident_id,
        "incidentType": dispatch.incident.incident_type,
        "incidentLocation": dispatch.incident.location_name,
        "etaMinutes": round(route.duration_seconds / 60.0, 1) if route else None,
        "status": status_map.get(dispatch.response_stage, dispatch.response_stage),
        "route": serialize_route(route).model_dump(mode="json") if route else None,
        "hospitalId": dispatch.hospital_id,
        "hospitalName": dispatch.hospital.name if dispatch.hospital else None,
    }

@router.post("/{ambulance_id}/location")
async def update_ambulance_location(
    ambulance_id: str, payload: AmbulanceLocationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("AMBULANCE", "DISPATCHER")),
):
    _assert_ambulance_access(current_user, ambulance_id)
    ambulance = db.query(Ambulance).filter(Ambulance.id == ambulance_id).first()
    if not ambulance:
        raise HTTPException(status_code=404, detail=f"Ambulance '{ambulance_id}' not found")

    now = datetime.now(timezone.utc)
    ambulance.latitude = payload.latitude
    ambulance.longitude = payload.longitude
    ambulance.geom = point_wkt(payload.latitude, payload.longitude)
    ambulance.updated_at = now

    dispatch = (db.query(DispatchRecord)
        .options(joinedload(DispatchRecord.incident), joinedload(DispatchRecord.hospital), joinedload(DispatchRecord.routes))
        .filter(DispatchRecord.ambulance_id == ambulance_id, DispatchRecord.response_stage != "Completed")
        .order_by(DispatchRecord.assigned_at.desc()).first())

    route_record = next((r for r in (dispatch.routes if dispatch else []) if r.is_active), None)
    rerouted = False
    deviation = None
    prior_officer_ids: set[str] = set()
    route_payload = None
    created_notifications = []

    if dispatch and route_record and len(route_record.coordinates_json or []) >= 2:
        prior_officer_ids = {
            n.officer_id for n in db.query(PoliceNotification)
            .filter(PoliceNotification.route_id == route_record.id).all()
        }
        settings = get_settings()
        service_check = check_deviation_with_service(
            settings, current_lat=payload.latitude, current_lon=payload.longitude,
            route_coordinates_lat_lon=route_record.coordinates_json,
            threshold_meters=settings.route_deviation_threshold_meters,
        )
        deviation = service_check or _local_route_deviation(
            route_record.coordinates_json, payload.latitude, payload.longitude,
            settings.route_deviation_threshold_meters,
        )
        created_at = route_record.created_at
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        age_seconds = (now - created_at.astimezone(timezone.utc)).total_seconds()
        cooldown_ok = age_seconds >= settings.route_reroute_cooldown_seconds
        # GPS accuracy is part of the uncertainty budget. Avoid rerouting on a
        # low-confidence fix that cannot reliably distinguish a deviation.
        gps_confident = payload.accuracy_meters is None or payload.accuracy_meters <= max(
            settings.route_deviation_threshold_meters, 75.0
        )
        if deviation.get("off_route") and cooldown_ok and gps_confident:
            if route_record.route_phase == "TO_HOSPITAL":
                if not dispatch.hospital:
                    db.rollback()
                    raise HTTPException(status_code=409, detail="Active hospital route has no selected hospital")
                end_lat, end_lon = dispatch.hospital.latitude, dispatch.hospital.longitude
                direction = f"{ambulance.unit_name} → {dispatch.hospital.name}"
                hospital_destination = dispatch.hospital.name
            else:
                end_lat, end_lon = dispatch.incident.latitude, dispatch.incident.longitude
                direction = f"{ambulance.unit_name} → {dispatch.incident.location_name}"
                hospital_destination = dispatch.hospital.name if dispatch.hospital else None
            new_route, created_notifications = create_route_and_notifications(
                db, dispatch=dispatch, incident=dispatch.incident, ambulance=ambulance,
                route_phase=route_record.route_phase,
                start_lat=payload.latitude, start_lon=payload.longitude,
                end_lat=end_lat, end_lon=end_lon, route_direction=direction,
                hospital_destination=hospital_destination, actor=current_user,
            )
            route_payload = serialize_route(new_route).model_dump(mode="json")
            rerouted = True

    # Keep high-frequency GPS telemetry out of the audit table. Record the
    # operationally significant route deviation/reroute event instead.
    if rerouted:
        record_audit_log(
            db, actor=current_user, action="AMBULANCE_ROUTE_REROUTED",
            entity_type="ambulance", entity_id=ambulance.id,
            details={"source": payload.source, "accuracy_meters": payload.accuracy_meters,
                     "distance_to_route_meters": (deviation or {}).get("distance_to_route_meters")},
        )
    db.commit()
    db.refresh(ambulance)
    location_message = {
        "ambulance_id": ambulance.id, "latitude": ambulance.latitude,
        "longitude": ambulance.longitude, "accuracy_meters": payload.accuracy_meters,
        "heading_degrees": payload.heading_degrees, "speed_meters_per_second": payload.speed_meters_per_second,
        "recorded_at": (payload.recorded_at or now).isoformat(), "received_at": now.isoformat(),
        "source": payload.source, "rerouted": rerouted, "deviation": deviation,
    }
    officer_ids = prior_officer_ids | {n.officer_id for n in created_notifications}
    await ws_manager.emit("ambulance_location_updated", location_message, ambulance_ids=[ambulance.id], officer_ids=list(officer_ids))
    if rerouted and route_payload:
        await ws_manager.emit("route_rerouted", {"dispatch_id": dispatch.id, "route": route_payload, "deviation": deviation}, ambulance_ids=[ambulance.id], officer_ids=list(officer_ids))
        if created_notifications:
            await ws_manager.emit("police_notified", {"dispatch_id": dispatch.id, "incident_id": dispatch.incident_id, "notifications": [serialize_police_notification(n).model_dump(mode="json") for n in created_notifications]}, officer_ids=list({n.officer_id for n in created_notifications}))
    return {"status": "ok", "ambulance": AmbulanceResponse.model_validate(ambulance, from_attributes=True).model_dump(mode="json"), "rerouted": rerouted, "deviation": deviation}

@router.patch("/{ambulance_id}/status", response_model=dict)
async def update_ambulance_status(
    ambulance_id: str, payload: AmbulanceStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("AMBULANCE", "DISPATCHER")),
):
    _assert_ambulance_access(current_user, ambulance_id)
    ambulance = db.query(Ambulance).filter(Ambulance.id == ambulance_id).first()
    if not ambulance:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Ambulance '{ambulance_id}' not found")
    dispatch, new_route, created_notifications = apply_ambulance_stage_transition(
        db, ambulance=ambulance, new_stage=payload.status, hospital_id=payload.hospital_id, actor=current_user,
    )
    if not dispatch:
        raise HTTPException(status_code=400, detail=f"Ambulance '{ambulance_id}' has no active dispatch assignment.")
    db.commit(); db.refresh(ambulance)
    dispatch_summary = serialize_dispatch(dispatch)
    response_payload = {"ambulance": AmbulanceResponse.model_validate(ambulance, from_attributes=True).model_dump(mode="json"), "dispatch": dispatch_summary.model_dump(mode="json")}
    await ws_manager.emit("ambulance_status_updated", response_payload, ambulance_ids=[ambulance.id])
    if new_route:
        await ws_manager.emit("hospital_route_generated", serialize_route(new_route).model_dump(mode="json"), ambulance_ids=[ambulance.id])
    if created_notifications:
        await ws_manager.emit("police_notified", {"dispatch_id": dispatch.id, "incident_id": dispatch.incident_id, "notifications": [serialize_police_notification(n).model_dump(mode="json") for n in created_notifications]}, officer_ids=list({n.officer_id for n in created_notifications}))
    if payload.status == "Completed":
        await ws_manager.emit("incident_completed", {"incident_id": dispatch.incident_id, "dispatch_id": dispatch.id, "ambulance_id": ambulance.id}, ambulance_ids=[ambulance.id])
    return response_payload

@router.patch("/{ambulance_id}/assignments/{assignment_id}/status", response_model=dict)
async def update_assignment_status_contract(
    ambulance_id: str, assignment_id: str, payload: Member4AmbulanceStageUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("AMBULANCE", "DISPATCHER")),
):
    _assert_ambulance_access(current_user, ambulance_id)
    dispatch = db.query(DispatchRecord).filter(DispatchRecord.id == assignment_id, DispatchRecord.ambulance_id == ambulance_id).first()
    if not dispatch or dispatch.response_stage == "Completed":
        raise HTTPException(status_code=404, detail="Active assignment not found")
    mapping = {
        "ASSIGNED": "Assigned", "EN_ROUTE_TO_SCENE": "En route to accident",
        "ARRIVED_AT_SCENE": "Arrived at accident", "PATIENT_ONBOARD": "Patient onboard",
        "EN_ROUTE_TO_HOSPITAL": "En route to hospital", "ARRIVED_AT_HOSPITAL": "Arrived at hospital",
        "COMPLETED": "Completed",
    }
    return await update_ambulance_status(ambulance_id, AmbulanceStatusUpdate(status=mapping[payload.status], hospital_id=payload.hospital_id), db, current_user)
