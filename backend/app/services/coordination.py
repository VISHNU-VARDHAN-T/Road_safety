from datetime import datetime, timezone
from sqlalchemy.orm import Session, joinedload

from app.models.domain import (
    Ambulance,
    DispatchRecord,
    Hospital,
    Incident,
    PoliceCheckpoint,
    PoliceNotification,
    RouteRecord,
    User,
)
from app.models.types import linestring_wkt
from app.schemas.api import (
    DispatchSummary,
    IncidentResponse,
    PoliceNotificationResponse,
    RouteResponse,
)
from app.services.audit import record_audit_log
from app.services.geospatial import match_checkpoints_along_route
from app.services.osrm import calculate_route
from app.services.recommendation import recommend_hospitals
from app.services.routing_client import plan_route_with_service
from app.core.config import get_settings


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def serialize_route(route: RouteRecord) -> RouteResponse:
    return RouteResponse(
        id=route.id,
        dispatch_id=route.dispatch_id,
        route_phase=route.route_phase,
        is_active=route.is_active,
        distance_meters=route.distance_meters,
        duration_seconds=route.duration_seconds,
        distance_km=round(route.distance_meters / 1000.0, 2),
        eta_minutes=round(max(route.duration_seconds / 60.0, 1.0), 1),
        routing_source=route.routing_source,
        fallback_reason=route.fallback_reason,
        coordinates=route.coordinates_json,
        created_at=route.created_at,
    )


def serialize_police_notification(notif: PoliceNotification) -> PoliceNotificationResponse:
    return PoliceNotificationResponse(
        id=notif.id,
        dispatch_id=notif.dispatch_id,
        incident_id=notif.incident_id,
        ambulance_id=notif.ambulance_id,
        ambulance_unit=notif.ambulance.unit_name if notif.ambulance else None,
        checkpoint_id=notif.checkpoint_id,
        checkpoint_name=notif.checkpoint.name if notif.checkpoint else notif.checkpoint_id,
        corridor_area=notif.checkpoint.corridor_area if notif.checkpoint else "",
        checkpoint_latitude=notif.checkpoint.latitude if notif.checkpoint else 0.0,
        checkpoint_longitude=notif.checkpoint.longitude if notif.checkpoint else 0.0,
        officer_id=notif.officer_id,
        officer_name=notif.officer.name if notif.officer else notif.officer_id,
        route_id=notif.route_id,
        route_phase=notif.route_phase,
        route_order=notif.route_order,
        distance_to_route_meters=notif.distance_to_route_meters,
        route_direction=notif.route_direction,
        eta_minutes=notif.eta_minutes,
        incident_location=notif.incident.location_name if notif.incident else None,
        hospital_destination=notif.hospital_destination,
        status=notif.status,
        acknowledged_at=notif.acknowledged_at,
        clearing_started_at=notif.clearing_started_at,
        cleared_at=notif.cleared_at,
        ambulance_latitude=notif.ambulance.latitude if notif.ambulance else None,
        ambulance_longitude=notif.ambulance.longitude if notif.ambulance else None,
        incident_latitude=notif.incident.latitude if notif.incident else None,
        incident_longitude=notif.incident.longitude if notif.incident else None,
        route_coordinates=notif.route.coordinates_json if notif.route else [],
        created_at=notif.created_at,
    )


def serialize_dispatch(dispatch: DispatchRecord) -> DispatchSummary:
    routes = [serialize_route(r) for r in (dispatch.routes or [])]
    active_route = next((r for r in routes if r.is_active), routes[0] if routes else None)
    notifications = [
        serialize_police_notification(n)
        for n in sorted(
            [n for n in (dispatch.police_notifications or []) if active_route is None or n.route_id == active_route.id],
            key=lambda item: (item.route_phase != (active_route.route_phase if active_route else "TO_ACCIDENT"), item.route_order),
        )
    ]
    return DispatchSummary(
        id=dispatch.id,
        incident_id=dispatch.incident_id,
        ambulance_id=dispatch.ambulance_id,
        hospital_id=dispatch.hospital_id,
        hospital_name=dispatch.hospital.name if dispatch.hospital else None,
        response_stage=dispatch.response_stage,
        recommendation_reason=dispatch.recommendation_reason,
        assigned_at=dispatch.assigned_at,
        arrived_at_scene_at=dispatch.arrived_at_scene_at,
        patient_onboard_at=dispatch.patient_onboard_at,
        arrived_at_hospital_at=dispatch.arrived_at_hospital_at,
        completed_at=dispatch.completed_at,
        active_route=active_route,
        routes=routes,
        police_notifications=notifications,
    )


def serialize_incident(incident: Incident) -> IncidentResponse:
    active_dispatch = incident.dispatches[0] if incident.dispatches else None
    return IncidentResponse(
        id=incident.id,
        incident_type=incident.incident_type,
        severity=incident.severity,
        priority=incident.priority,
        location_name=incident.location_name,
        latitude=incident.latitude,
        longitude=incident.longitude,
        report_source=incident.report_source,
        description=incident.description,
        reported_at=incident.reported_at,
        status=incident.status,
        created_at=incident.created_at,
        updated_at=incident.updated_at,
        active_dispatch=serialize_dispatch(active_dispatch) if active_dispatch else None,
    )


def _next_notification_id(db: Session) -> str:
    existing_ids = [row[0] for row in db.query(PoliceNotification.id).all()]
    max_num = 0
    for item in existing_ids:
        if item.startswith("PN-"):
            try:
                max_num = max(max_num, int(item.split("-")[1]))
            except (ValueError, IndexError):
                pass
    return f"PN-{max_num + 1:04d}"


def create_route_and_notifications(
    db: Session,
    *,
    dispatch: DispatchRecord,
    incident: Incident,
    ambulance: Ambulance,
    route_phase: str,
    start_lat: float,
    start_lon: float,
    end_lat: float,
    end_lon: float,
    route_direction: str,
    hospital_destination: str | None = None,
    actor: User | None = None,
    allow_network: bool = True,
) -> tuple[RouteRecord, list[PoliceNotification]]:
    # Deactivate prior routes for this dispatch so only one route is active at a time
    for existing_route in db.query(RouteRecord).filter(RouteRecord.dispatch_id == dispatch.id).all():
        existing_route.is_active = False

    settings = get_settings()
    active_officer_ids = {
        officer_id
        for (officer_id,) in db.query(User.police_officer_id)
        .filter(
            User.role == "POLICE",
            User.is_active.is_(True),
            User.police_officer_id.isnot(None),
        )
        .all()
    }
    checkpoints = (
        db.query(PoliceCheckpoint)
        .options(joinedload(PoliceCheckpoint.officers))
        .filter(PoliceCheckpoint.on_duty.is_(True))
        .all()
    )
    # A checkpoint can only generate an actionable alert when an active login
    # account is linked to its on-duty officer record.
    checkpoints = [
        checkpoint for checkpoint in checkpoints
        if any(officer.on_duty and officer.id in active_officer_ids for officer in (checkpoint.officers or []))
    ]
    service_plan = plan_route_with_service(
        settings,
        start_lat=start_lat, start_lon=start_lon, end_lat=end_lat, end_lon=end_lon,
        checkpoints=checkpoints, corridor_width_meters=settings.corridor_radius_meters,
    )
    if service_plan is not None:
        route_res, matched = service_plan
    else:
        route_res = calculate_route(start_lat, start_lon, end_lat, end_lon, allow_network=allow_network)
        matched = match_checkpoints_along_route(
            route_coords_lat_lon=route_res.coordinates,
            total_duration_seconds=route_res.duration_seconds,
            checkpoints=checkpoints,
            corridor_radius_meters=settings.corridor_radius_meters,
        )

    route_record = RouteRecord(
        dispatch_id=dispatch.id,
        route_phase=route_phase,
        is_active=True,
        distance_meters=route_res.distance_meters,
        duration_seconds=route_res.duration_seconds,
        routing_source=route_res.routing_source,
        fallback_reason=route_res.fallback_reason,
        coordinates_json=route_res.coordinates,
        geom=linestring_wkt(route_res.coordinates),
    )
    db.add(route_record)
    db.flush()

    created_notifications: list[PoliceNotification] = []
    for item in matched:
        cp = item.checkpoint
        on_duty_officer = next((off for off in cp.officers if off.on_duty and off.id in active_officer_ids), None)
        if not on_duty_officer:
            continue

        existing_notif = (
            db.query(PoliceNotification)
            .filter(
                PoliceNotification.dispatch_id == dispatch.id,
                PoliceNotification.route_phase == route_phase,
                PoliceNotification.checkpoint_id == cp.id,
            )
            .first()
        )
        if existing_notif:
            # Reuse the unique dispatch/phase/checkpoint notification on reroute.
            # Reset it so the officer sees and acknowledges the updated corridor request.
            existing_notif.route_id = route_record.id
            existing_notif.officer_id = on_duty_officer.id
            existing_notif.route_order = item.route_order
            existing_notif.distance_to_route_meters = item.distance_to_route_meters
            existing_notif.route_direction = route_direction
            existing_notif.eta_minutes = item.eta_minutes
            existing_notif.hospital_destination = hospital_destination
            existing_notif.status = "Pending"
            existing_notif.acknowledged_at = None
            existing_notif.clearing_started_at = None
            existing_notif.cleared_at = None
            existing_notif.updated_at = _utcnow()
            db.flush()
            created_notifications.append(existing_notif)
            continue

        notif = PoliceNotification(
            id=_next_notification_id(db),
            dispatch_id=dispatch.id,
            incident_id=incident.id,
            ambulance_id=ambulance.id,
            checkpoint_id=cp.id,
            officer_id=on_duty_officer.id,
            route_id=route_record.id,
            route_phase=route_phase,
            route_order=item.route_order,
            distance_to_route_meters=item.distance_to_route_meters,
            route_direction=route_direction,
            eta_minutes=item.eta_minutes,
            hospital_destination=hospital_destination,
            status="Pending",
        )
        db.add(notif)
        db.flush()
        created_notifications.append(notif)

    record_audit_log(
        db,
        actor=actor,
        action="ROUTE_AND_NOTIFICATIONS_CREATED",
        entity_type="route",
        entity_id=str(route_record.id),
        details={
            "dispatch_id": dispatch.id,
            "route_phase": route_phase,
            "routing_source": route_record.routing_source,
            "matched_checkpoints": [n.checkpoint_id for n in created_notifications],
        },
    )
    return route_record, created_notifications


def apply_ambulance_stage_transition(
    db: Session,
    *,
    ambulance: Ambulance,
    new_stage: str,
    hospital_id: str | None = None,
    actor: User | None = None,
) -> tuple[DispatchRecord | None, RouteRecord | None, list[PoliceNotification]]:
    dispatch = (
        db.query(DispatchRecord)
        .options(
            joinedload(DispatchRecord.incident),
            joinedload(DispatchRecord.hospital),
            joinedload(DispatchRecord.routes),
        )
        .filter(
            DispatchRecord.ambulance_id == ambulance.id,
            DispatchRecord.response_stage != "Completed",
        )
        .order_by(DispatchRecord.assigned_at.desc())
        .first()
    )
    if not dispatch:
        return None, None, []

    now = _utcnow()
    incident = dispatch.incident
    dispatch.response_stage = new_stage
    dispatch.updated_at = now
    incident.status = new_stage
    incident.updated_at = now

    if new_stage == "Arrived at accident" and not dispatch.arrived_at_scene_at:
        dispatch.arrived_at_scene_at = now
    elif new_stage == "Patient onboard":
        if not dispatch.arrived_at_scene_at:
            dispatch.arrived_at_scene_at = now
        if not dispatch.patient_onboard_at:
            dispatch.patient_onboard_at = now
    elif new_stage == "Arrived at hospital" and not dispatch.arrived_at_hospital_at:
        dispatch.arrived_at_hospital_at = now
    elif new_stage == "Completed":
        if not dispatch.arrived_at_hospital_at:
            dispatch.arrived_at_hospital_at = now
        dispatch.completed_at = now

    # Return ambulance to Available once mission is Completed; otherwise reflect stage
    ambulance.status = "Available" if new_stage == "Completed" else new_stage
    ambulance.updated_at = now

    if hospital_id:
        hosp = db.query(Hospital).filter(Hospital.id == hospital_id).first()
        if hosp:
            dispatch.hospital_id = hosp.id
            dispatch.hospital = hosp

    new_route: RouteRecord | None = None
    new_notifications: list[PoliceNotification] = []

    has_hospital_route = any(r.route_phase == "TO_HOSPITAL" for r in (dispatch.routes or []))
    if new_stage in {"Patient onboard", "En route to hospital"} and not has_hospital_route:
        hospital = dispatch.hospital
        if not hospital:
            recs = recommend_hospitals(db, incident)
            if recs:
                hospital = db.query(Hospital).filter(Hospital.id == recs[0].hospital_id).first()
                if hospital:
                    dispatch.hospital_id = hospital.id
                    dispatch.hospital = hospital

        if hospital:
            new_route, new_notifications = create_route_and_notifications(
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
                actor=actor,
            )

    record_audit_log(
        db,
        actor=actor,
        action="AMBULANCE_STAGE_UPDATED",
        entity_type="dispatch",
        entity_id=dispatch.id,
        details={
            "ambulance_id": ambulance.id,
            "incident_id": incident.id,
            "new_stage": new_stage,
            "hospital_id": dispatch.hospital_id,
            "hospital_route_generated": bool(new_route),
        },
    )
    return dispatch, new_route, new_notifications
