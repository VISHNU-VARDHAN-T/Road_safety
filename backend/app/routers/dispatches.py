from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session, joinedload

from app.core.security import get_current_user, require_roles
from app.database import get_db
from app.models.domain import Ambulance, DispatchRecord, PoliceNotification, User
from app.schemas.api import DispatchSummary
from app.services.coordination import (
    create_route_and_notifications,
    serialize_dispatch,
    serialize_police_notification,
    serialize_route,
)
from app.websocket.manager import ws_manager

router = APIRouter(prefix="/dispatches", tags=["Dispatches & Routing"])


class RouteCalculationRequest(BaseModel):
    route_phase: str = "TO_ACCIDENT"


def _load_dispatch_or_404(db: Session, dispatch_id: str) -> DispatchRecord:
    dispatch = (
        db.query(DispatchRecord)
        .options(
            joinedload(DispatchRecord.incident),
            joinedload(DispatchRecord.hospital),
            joinedload(DispatchRecord.ambulance),
            joinedload(DispatchRecord.routes),
            joinedload(DispatchRecord.police_notifications).joinedload(PoliceNotification.checkpoint),
            joinedload(DispatchRecord.police_notifications).joinedload(PoliceNotification.officer),
            joinedload(DispatchRecord.police_notifications).joinedload(PoliceNotification.ambulance),
            joinedload(DispatchRecord.police_notifications).joinedload(PoliceNotification.incident),
        )
        .filter(DispatchRecord.id == dispatch_id)
        .first()
    )
    if not dispatch:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Dispatch '{dispatch_id}' not found")
    return dispatch


@router.get("", response_model=list[DispatchSummary])
def list_dispatches(
    ambulance_id: str | None = Query(default=None),
    active_only: bool = Query(default=False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(DispatchRecord).options(
        joinedload(DispatchRecord.incident),
        joinedload(DispatchRecord.hospital),
        joinedload(DispatchRecord.routes),
        joinedload(DispatchRecord.police_notifications).joinedload(PoliceNotification.checkpoint),
        joinedload(DispatchRecord.police_notifications).joinedload(PoliceNotification.officer),
        joinedload(DispatchRecord.police_notifications).joinedload(PoliceNotification.ambulance),
        joinedload(DispatchRecord.police_notifications).joinedload(PoliceNotification.incident),
    )

    if current_user.role == "AMBULANCE" and current_user.ambulance_id:
        query = query.filter(DispatchRecord.ambulance_id == current_user.ambulance_id)
    elif ambulance_id:
        query = query.filter(DispatchRecord.ambulance_id == ambulance_id)

    if active_only:
        query = query.filter(DispatchRecord.response_stage != "Completed")

    records = query.order_by(DispatchRecord.assigned_at.desc()).all()
    return [serialize_dispatch(item) for item in records]


@router.get("/{dispatch_id}", response_model=DispatchSummary)
def get_dispatch(
    dispatch_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    dispatch = _load_dispatch_or_404(db, dispatch_id)
    if current_user.role == "AMBULANCE" and current_user.ambulance_id != dispatch.ambulance_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized for this dispatch")
    return serialize_dispatch(dispatch)


@router.post("/{dispatch_id}/route", response_model=DispatchSummary)
async def calculate_dispatch_route(
    dispatch_id: str,
    payload: RouteCalculationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("DISPATCHER", "AMBULANCE")),
):
    dispatch = _load_dispatch_or_404(db, dispatch_id)
    if current_user.role == "AMBULANCE" and current_user.ambulance_id != dispatch.ambulance_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized for this dispatch")

    incident = dispatch.incident
    ambulance = db.query(Ambulance).filter(Ambulance.id == dispatch.ambulance_id).first()
    if not ambulance:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assigned ambulance not found")

    phase = payload.route_phase
    if phase == "TO_HOSPITAL":
        if not dispatch.hospital:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No hospital has been selected for this dispatch yet.",
            )
        start_lat, start_lon = incident.latitude, incident.longitude
        end_lat, end_lon = dispatch.hospital.latitude, dispatch.hospital.longitude
        direction = f"{incident.location_name} → {dispatch.hospital.name}"
        hospital_dest = dispatch.hospital.name
    elif phase == "TO_ACCIDENT":
        start_lat, start_lon = ambulance.latitude, ambulance.longitude
        end_lat, end_lon = incident.latitude, incident.longitude
        direction = f"{ambulance.unit_name} → {incident.location_name}"
        hospital_dest = dispatch.hospital.name if dispatch.hospital else None
    else:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="route_phase must be TO_ACCIDENT or TO_HOSPITAL")

    route_record, created_notifications = create_route_and_notifications(
        db,
        dispatch=dispatch,
        incident=incident,
        ambulance=ambulance,
        route_phase=phase,
        start_lat=start_lat,
        start_lon=start_lon,
        end_lat=end_lat,
        end_lon=end_lon,
        route_direction=direction,
        hospital_destination=hospital_dest,
        actor=current_user,
    )
    db.commit()

    refreshed = _load_dispatch_or_404(db, dispatch_id)
    summary = serialize_dispatch(refreshed)
    event_name = "hospital_route_generated" if phase == "TO_HOSPITAL" else "route_generated"
    await ws_manager.emit(
        event_name,
        serialize_route(route_record).model_dump(mode="json"),
        ambulance_ids=[ambulance.id],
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
