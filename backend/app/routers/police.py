from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.core.security import get_current_user, require_roles
from app.database import get_db
from app.models.domain import PoliceCheckpoint, PoliceNotification, PoliceOfficer, RouteRecord, User
from app.schemas.api import PoliceNotificationResponse, PoliceNotificationStatusUpdate, Member4PoliceStatusUpdate
from app.services.audit import record_audit_log
from app.services.coordination import serialize_police_notification
from app.websocket.manager import ws_manager

router = APIRouter(prefix="/police", tags=["Police Coordination"])


def _load_notification_or_404(db: Session, notification_id: str) -> PoliceNotification:
    notif = (
        db.query(PoliceNotification)
        .options(
            joinedload(PoliceNotification.checkpoint),
            joinedload(PoliceNotification.officer),
            joinedload(PoliceNotification.ambulance),
            joinedload(PoliceNotification.incident),
            joinedload(PoliceNotification.route),
        )
        .filter(PoliceNotification.id == notification_id)
        .first()
    )
    if not notif:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Police notification '{notification_id}' not found",
        )
    return notif


@router.get("/checkpoints", response_model=list[dict])
def list_checkpoints(
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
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
        .order_by(PoliceCheckpoint.id.asc())
        .all()
    )
    return [
        {
            "id": cp.id,
            "name": cp.name,
            "corridor_area": cp.corridor_area,
            "latitude": cp.latitude,
            "longitude": cp.longitude,
            "on_duty": cp.on_duty and any(off.on_duty and off.id in active_officer_ids for off in cp.officers),
            "is_demo_data": cp.is_demo_data,
            "officers": [
                {
                    "id": off.id,
                    "name": off.name,
                    "badge_number": off.badge_number,
                    "on_duty": off.on_duty,
                }
                for off in cp.officers if off.on_duty and off.id in active_officer_ids
            ],
        }
        for cp in checkpoints
    ]


@router.get("/notifications", response_model=list[PoliceNotificationResponse])
def list_police_notifications(
    status_filter: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("DISPATCHER", "POLICE")),
):
    query = db.query(PoliceNotification).join(PoliceOfficer, PoliceNotification.officer_id == PoliceOfficer.id).join(
        User, User.police_officer_id == PoliceOfficer.id
    ).filter(User.role == "POLICE", User.is_active.is_(True)).options(
        joinedload(PoliceNotification.checkpoint),
        joinedload(PoliceNotification.officer),
        joinedload(PoliceNotification.ambulance),
        joinedload(PoliceNotification.incident),
    )
    active_route_ids = db.query(RouteRecord.id).filter(RouteRecord.is_active.is_(True))
    query = query.filter(PoliceNotification.route_id.in_(active_route_ids))
    if current_user.role == "POLICE":
        if not current_user.police_officer_id:
            return []
        query = query.filter(PoliceNotification.officer_id == current_user.police_officer_id)

    if status_filter and status_filter.lower() != "all":
        query = query.filter(PoliceNotification.status == status_filter)

    items = query.order_by(PoliceNotification.created_at.desc(), PoliceNotification.route_order.asc()).all()
    return [serialize_police_notification(item) for item in items]


def _ensure_police_owns_notification(current_user: User, notif: PoliceNotification) -> None:
    if current_user.role == "POLICE" and notif.officer_id != current_user.police_officer_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Police officers can only update notifications assigned to their checkpoint/account.",
        )


@router.post("/notifications/{notification_id}/acknowledge", response_model=PoliceNotificationResponse)
async def acknowledge_notification(
    notification_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("POLICE", "DISPATCHER")),
):
    notif = _load_notification_or_404(db, notification_id)
    _ensure_police_owns_notification(current_user, notif)
    if not notif.route or not notif.route.is_active:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This alert belongs to an inactive route and cannot be updated.")

    now = datetime.now(timezone.utc)
    if notif.status == "Pending":
        notif.status = "Acknowledged"
    if not notif.acknowledged_at:
        notif.acknowledged_at = now
    notif.updated_at = now

    record_audit_log(
        db,
        actor=current_user,
        action="POLICE_NOTIFICATION_ACKNOWLEDGED",
        entity_type="police_notification",
        entity_id=notif.id,
        details={"checkpoint_id": notif.checkpoint_id, "status": notif.status},
    )
    db.commit()

    serialized = serialize_police_notification(_load_notification_or_404(db, notification_id))
    await ws_manager.emit(
        "police_acknowledged",
        serialized.model_dump(mode="json"),
        ambulance_ids=[notif.ambulance_id],
        officer_ids=[notif.officer_id],
    )
    return serialized


@router.patch("/notifications/{notification_id}/status", response_model=PoliceNotificationResponse)
async def update_notification_status(
    notification_id: str,
    payload: PoliceNotificationStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("POLICE", "DISPATCHER")),
):
    notif = _load_notification_or_404(db, notification_id)
    _ensure_police_owns_notification(current_user, notif)
    if not notif.route or not notif.route.is_active:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This alert belongs to an inactive route and cannot be updated.")

    now = datetime.now(timezone.utc)
    notif.status = payload.status
    if not notif.acknowledged_at:
        notif.acknowledged_at = now
    if payload.status == "Clearing" and not notif.clearing_started_at:
        notif.clearing_started_at = now
    if payload.status == "Cleared":
        if not notif.clearing_started_at:
            notif.clearing_started_at = now
        notif.cleared_at = now
    notif.updated_at = now

    record_audit_log(
        db,
        actor=current_user,
        action="POLICE_CLEARANCE_UPDATED",
        entity_type="police_notification",
        entity_id=notif.id,
        details={"checkpoint_id": notif.checkpoint_id, "status": notif.status},
    )
    db.commit()

    serialized = serialize_police_notification(_load_notification_or_404(db, notification_id))
    await ws_manager.emit(
        "police_status_updated",
        serialized.model_dump(mode="json"),
        ambulance_ids=[notif.ambulance_id],
        officer_ids=[notif.officer_id],
    )
    return serialized


@router.get("/{officer_id}/alerts", response_model=dict)
def get_officer_alerts(
    officer_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("POLICE", "DISPATCHER")),
):
    if current_user.role == "POLICE" and current_user.police_officer_id != officer_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorised for this officer ID")
    query = (
        db.query(PoliceNotification)
        .options(
            joinedload(PoliceNotification.checkpoint), joinedload(PoliceNotification.officer),
            joinedload(PoliceNotification.ambulance), joinedload(PoliceNotification.incident),
            joinedload(PoliceNotification.route),
        )
        .join(RouteRecord, PoliceNotification.route_id == RouteRecord.id)
        .join(PoliceOfficer, PoliceNotification.officer_id == PoliceOfficer.id)
        .join(User, User.police_officer_id == PoliceOfficer.id)
        .filter(
            PoliceNotification.officer_id == officer_id,
            RouteRecord.is_active.is_(True),
            User.role == "POLICE",
            User.is_active.is_(True),
        )
        .order_by(PoliceNotification.created_at.desc(), PoliceNotification.route_order.asc())
    )
    return {"alerts": [serialize_police_notification(item).model_dump(mode="json") for item in query.all()]}


@router.patch("/alerts/{alert_id}/status", response_model=PoliceNotificationResponse)
async def update_alert_status_contract(
    alert_id: str,
    payload: Member4PoliceStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("POLICE", "DISPATCHER")),
):
    normalised = {
        "ACKNOWLEDGED": "Acknowledged", "CLEARING": "Clearing",
        "CLEARED": "Cleared", "UNABLE_TO_CLEAR": "Unable to clear",
    }[payload.status]
    return await update_notification_status(alert_id, PoliceNotificationStatusUpdate(status=normalised), db, current_user)
