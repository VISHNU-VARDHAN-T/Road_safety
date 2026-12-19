from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.core.security import get_current_user, require_roles
from app.database import get_db
from app.models.domain import (
    Ambulance,
    DispatchRecord,
    Hospital,
    Incident,
    PoliceNotification,
    User,
)
from app.models.types import point_wkt
from app.schemas.api import (
    AmbulanceRecommendationItem,
    AssignAmbulanceRequest,
    AssignHospitalRequest,
    DispatchSummary,
    HospitalRecommendationItem,
    IncidentCreate,
    IncidentResponse,
    IncidentStatusUpdate,
)
from app.services.audit import record_audit_log
from app.services.coordination import (
    create_route_and_notifications,
    serialize_dispatch,
    serialize_incident,
    serialize_police_notification,
    serialize_route,
)
from app.services.recommendation import recommend_ambulances, recommend_hospitals
from app.websocket.manager import ws_manager

router = APIRouter(prefix="/incidents", tags=["Incidents & Assignments"])


def _next_incident_id(db: Session) -> str:
    ids = [row[0] for row in db.query(Incident.id).all()]
    max_seq = 142
    for item in ids:
        parts = item.split("-")
        if len(parts) == 3 and parts[2].isdigit():
            max_seq = max(max_seq, int(parts[2]))
    return f"RC-2026-{max_seq + 1:04d}"


def _next_dispatch_id(db: Session) -> str:
    ids = [row[0] for row in db.query(DispatchRecord.id).all()]
    max_seq = 0
    for item in ids:
        parts = item.split("-")
        if len(parts) == 3 and parts[2].isdigit():
            max_seq = max(max_seq, int(parts[2]))
    return f"DSP-2026-{max_seq + 1:04d}"


def _load_incident_or_404(db: Session, incident_id: str) -> Incident:
    incident = (
        db.query(Incident)
        .options(
            joinedload(Incident.dispatches).joinedload(DispatchRecord.hospital),
            joinedload(Incident.dispatches).joinedload(DispatchRecord.routes),
            joinedload(Incident.dispatches)
            .joinedload(DispatchRecord.police_notifications)
            .joinedload(PoliceNotification.checkpoint),
            joinedload(Incident.dispatches)
            .joinedload(DispatchRecord.police_notifications)
            .joinedload(PoliceNotification.officer),
            joinedload(Incident.dispatches)
            .joinedload(DispatchRecord.police_notifications)
            .joinedload(PoliceNotification.ambulance),
            joinedload(Incident.dispatches)
            .joinedload(DispatchRecord.police_notifications)
            .joinedload(PoliceNotification.incident),
        )
        .filter(Incident.id == incident_id)
        .first()
    )
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Incident '{incident_id}' not found")
    return incident


@router.get("", response_model=list[IncidentResponse])
def list_incidents(
    status_filter: str | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None),
    active_only: bool = Query(default=False),
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    query = db.query(Incident).options(
        joinedload(Incident.dispatches).joinedload(DispatchRecord.hospital),
        joinedload(Incident.dispatches).joinedload(DispatchRecord.routes),
        joinedload(Incident.dispatches)
        .joinedload(DispatchRecord.police_notifications)
        .joinedload(PoliceNotification.checkpoint),
        joinedload(Incident.dispatches)
        .joinedload(DispatchRecord.police_notifications)
        .joinedload(PoliceNotification.officer),
        joinedload(Incident.dispatches)
        .joinedload(DispatchRecord.police_notifications)
        .joinedload(PoliceNotification.ambulance),
        joinedload(Incident.dispatches)
        .joinedload(DispatchRecord.police_notifications)
        .joinedload(PoliceNotification.incident),
    )

    if active_only:
        query = query.filter(Incident.status != "Completed")
    if status_filter and status_filter.lower() != "all":
        if status_filter.lower() == "active":
            query = query.filter(Incident.status != "Completed")
        else:
            query = query.filter(Incident.status == status_filter)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            (Incident.id.ilike(pattern))
            | (Incident.incident_type.ilike(pattern))
            | (Incident.location_name.ilike(pattern))
        )

    incidents = query.order_by(Incident.created_at.desc()).all()
    return [serialize_incident(item) for item in incidents]


@router.post("", response_model=IncidentResponse, status_code=status.HTTP_201_CREATED)
async def create_incident(
    payload: IncidentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("DISPATCHER")),
):
    incident = Incident(
        id=_next_incident_id(db),
        incident_type=payload.incident_type.strip(),
        severity=payload.severity,
        priority=payload.priority,
        location_name=payload.location_name.strip(),
        latitude=payload.latitude,
        longitude=payload.longitude,
        geom=point_wkt(payload.latitude, payload.longitude),
        report_source=payload.report_source,
        description=payload.description.strip(),
        reported_at=payload.reported_at or datetime.now(timezone.utc),
        status="Reported",
        created_by_user_id=current_user.id,
    )
    db.add(incident)
    db.flush()
    record_audit_log(
        db,
        actor=current_user,
        action="INCIDENT_CREATED",
        entity_type="incident",
        entity_id=incident.id,
        details={"report_source": incident.report_source, "severity": incident.severity},
    )
    db.commit()

    full_incident = _load_incident_or_404(db, incident.id)
    serialized = serialize_incident(full_incident)
    await ws_manager.emit("incident_created", serialized.model_dump(mode="json"))
    return serialized


@router.get("/{incident_id}", response_model=IncidentResponse)
def get_incident(
    incident_id: str,
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    return serialize_incident(_load_incident_or_404(db, incident_id))


@router.patch("/{incident_id}/status", response_model=IncidentResponse)
async def update_incident_status(
    incident_id: str,
    payload: IncidentStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("DISPATCHER", "AMBULANCE")),
):
    incident = _load_incident_or_404(db, incident_id)
    incident.status = payload.status
    incident.updated_at = datetime.now(timezone.utc)

    active_dispatch = incident.dispatches[0] if incident.dispatches else None
    affected_ambulance_ids: list[str] = []
    if active_dispatch:
        active_dispatch.response_stage = payload.status
        active_dispatch.updated_at = datetime.now(timezone.utc)
        if payload.status == "Completed":
            active_dispatch.completed_at = datetime.now(timezone.utc)
            amb = db.query(Ambulance).filter(Ambulance.id == active_dispatch.ambulance_id).first()
            if amb:
                amb.status = "Available"
                affected_ambulance_ids.append(amb.id)

    record_audit_log(
        db,
        actor=current_user,
        action="INCIDENT_STATUS_UPDATED",
        entity_type="incident",
        entity_id=incident.id,
        details={"status": payload.status},
    )
    db.commit()

    updated = serialize_incident(_load_incident_or_404(db, incident_id))
    event_name = "incident_completed" if payload.status == "Completed" else "incident_status_updated"
    await ws_manager.emit(
        event_name,
        updated.model_dump(mode="json"),
        ambulance_ids=affected_ambulance_ids,
    )
    return updated


@router.post("/{incident_id}/ambulance-recommendations", response_model=list[AmbulanceRecommendationItem])
def get_ambulance_recommendations(
    incident_id: str,
    db: Session = Depends(get_db),
    _current_user: User = Depends(require_roles("DISPATCHER")),
):
    incident = _load_incident_or_404(db, incident_id)
    return recommend_ambulances(db, incident)


@router.post("/{incident_id}/assign-ambulance", response_model=DispatchSummary, status_code=status.HTTP_201_CREATED)
async def assign_ambulance(
    incident_id: str,
    payload: AssignAmbulanceRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("DISPATCHER")),
):
    incident = _load_incident_or_404(db, incident_id)
    existing_active = (
        db.query(DispatchRecord)
        .filter(DispatchRecord.incident_id == incident.id, DispatchRecord.response_stage != "Completed")
        .first()
    )
    if existing_active:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Incident '{incident.id}' already has active dispatch '{existing_active.id}'",
        )

    ambulance = db.query(Ambulance).filter(Ambulance.id == payload.ambulance_id).first()
    if not ambulance:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Ambulance '{payload.ambulance_id}' not found")
    if ambulance.status != "Available":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ambulance '{ambulance.id}' is not Available (current status: {ambulance.status})",
        )

    reason = payload.recommendation_reason or f"Confirmed by dispatcher {current_user.full_name}."
    dispatch = DispatchRecord(
        id=_next_dispatch_id(db),
        incident_id=incident.id,
        ambulance_id=ambulance.id,
        dispatched_by_user_id=current_user.id,
        response_stage="Assigned",
        recommendation_reason=reason,
    )
    db.add(dispatch)
    ambulance.status = "Assigned"
    ambulance.updated_at = datetime.now(timezone.utc)
    incident.status = "Assigned"
    incident.updated_at = datetime.now(timezone.utc)
    db.flush()

    route_record, created_notifications = create_route_and_notifications(
        db,
        dispatch=dispatch,
        incident=incident,
        ambulance=ambulance,
        route_phase="TO_ACCIDENT",
        start_lat=ambulance.latitude,
        start_lon=ambulance.longitude,
        end_lat=incident.latitude,
        end_lon=incident.longitude,
        route_direction=f"{ambulance.unit_name} → {incident.location_name}",
        hospital_destination=None,
        actor=current_user,
    )
    record_audit_log(
        db,
        actor=current_user,
        action="AMBULANCE_ASSIGNED",
        entity_type="dispatch",
        entity_id=dispatch.id,
        details={"incident_id": incident.id, "ambulance_id": ambulance.id},
    )
    db.commit()

    refreshed_incident = _load_incident_or_404(db, incident.id)
    dispatch_summary = serialize_dispatch(refreshed_incident.dispatches[0])

    await ws_manager.emit(
        "ambulance_assigned",
        dispatch_summary.model_dump(mode="json"),
        ambulance_ids=[ambulance.id],
    )
    await ws_manager.emit(
        "route_generated",
        serialize_route(route_record).model_dump(mode="json"),
        ambulance_ids=[ambulance.id],
    )
    if created_notifications:
        officer_ids = list({n.officer_id for n in created_notifications})
        await ws_manager.emit(
            "police_notified",
            {
                "dispatch_id": dispatch.id,
                "incident_id": incident.id,
                "notifications": [serialize_police_notification(n).model_dump(mode="json") for n in created_notifications],
            },
            officer_ids=officer_ids,
        )

    return dispatch_summary


@router.post("/{incident_id}/hospital-recommendations", response_model=list[HospitalRecommendationItem])
def get_hospital_recommendations(
    incident_id: str,
    db: Session = Depends(get_db),
    _current_user: User = Depends(require_roles("DISPATCHER")),
):
    incident = _load_incident_or_404(db, incident_id)
    return recommend_hospitals(db, incident)


@router.post("/{incident_id}/assign-hospital", response_model=DispatchSummary)
async def assign_hospital(
    incident_id: str,
    payload: AssignHospitalRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("DISPATCHER")),
):
    incident = _load_incident_or_404(db, incident_id)
    dispatch = incident.dispatches[0] if incident.dispatches else None
    if not dispatch:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Assign an ambulance to this incident before selecting a hospital.",
        )

    hospital = db.query(Hospital).filter(Hospital.id == payload.hospital_id).first()
    if not hospital:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Hospital '{payload.hospital_id}' not found")

    dispatch.hospital_id = hospital.id
    dispatch.hospital = hospital
    dispatch.updated_at = datetime.now(timezone.utc)

    created_notifications: list[PoliceNotification] = []
    new_route = None
    if dispatch.response_stage in {"Patient onboard", "En route to hospital"}:
        ambulance = db.query(Ambulance).filter(Ambulance.id == dispatch.ambulance_id).first()
        if ambulance:
            new_route, created_notifications = create_route_and_notifications(
                db,
                dispatch=dispatch,
                incident=incident,
                ambulance=ambulance,
                route_phase="TO_HOSPITAL",
                start_lat=incident.latitude,
                start_lon=incident.longitude,
                end_lat=hospital.latitude,
                end_lon=hospital.longitude,
                route_direction=f"{incident.location_name} → {hospital.name}",
                hospital_destination=hospital.name,
                actor=current_user,
            )

    record_audit_log(
        db,
        actor=current_user,
        action="HOSPITAL_ASSIGNED",
        entity_type="dispatch",
        entity_id=dispatch.id,
        details={"hospital_id": hospital.id, "hospital_name": hospital.name},
    )
    db.commit()

    refreshed = _load_incident_or_404(db, incident.id)
    summary = serialize_dispatch(refreshed.dispatches[0])
    await ws_manager.emit(
        "hospital_assigned",
        summary.model_dump(mode="json"),
        ambulance_ids=[dispatch.ambulance_id],
    )
    if new_route:
        await ws_manager.emit(
            "hospital_route_generated",
            serialize_route(new_route).model_dump(mode="json"),
            ambulance_ids=[dispatch.ambulance_id],
        )
    if created_notifications:
        await ws_manager.emit(
            "police_notified",
            {
                "dispatch_id": dispatch.id,
                "incident_id": incident.id,
                "notifications": [serialize_police_notification(n).model_dump(mode="json") for n in created_notifications],
            },
            officer_ids=list({n.officer_id for n in created_notifications}),
        )
    return summary
