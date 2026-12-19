from datetime import datetime, timezone
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.domain import Ambulance, DispatchRecord, Incident, PoliceNotification
from app.schemas.api import DashboardMetricsResponse


def compute_dashboard_metrics(db: Session) -> DashboardMetricsResponse:
    total_incidents = db.query(func.count(Incident.id)).scalar() or 0
    completed_incidents = (
        db.query(func.count(Incident.id)).filter(Incident.status == "Completed").scalar() or 0
    )
    total_active_incidents = total_incidents - completed_incidents

    total_ambulances = db.query(func.count(Ambulance.id)).scalar() or 0
    available_ambulances = (
        db.query(func.count(Ambulance.id)).filter(Ambulance.status == "Available").scalar() or 0
    )
    assigned_ambulances = total_ambulances - available_ambulances

    notified_officers = (
        db.query(func.count(func.distinct(PoliceNotification.officer_id))).scalar() or 0
    )
    pending_acks = (
        db.query(func.count(PoliceNotification.id))
        .filter(PoliceNotification.status == "Pending")
        .scalar()
        or 0
    )

    dispatches = (
        db.query(DispatchRecord, Incident)
        .join(Incident, DispatchRecord.incident_id == Incident.id)
        .all()
    )
    deltas: list[float] = []
    for dispatch, incident in dispatches:
        if dispatch.assigned_at and incident.reported_at:
            a = dispatch.assigned_at
            r = incident.reported_at
            if a.tzinfo is None:
                a = a.replace(tzinfo=timezone.utc)
            if r.tzinfo is None:
                r = r.replace(tzinfo=timezone.utc)
            diff = max((a - r).total_seconds(), 0.0)
            deltas.append(diff)

    if deltas:
        avg_seconds = sum(deltas) / len(deltas)
        mins = int(avg_seconds // 60)
        secs = int(round(avg_seconds % 60))
        if secs == 60:
            mins += 1
            secs = 0
        formatted = f"{mins:02d}:{secs:02d}"
    else:
        avg_seconds = None
        formatted = "--:--"

    return DashboardMetricsResponse(
        total_active_incidents=total_active_incidents,
        total_incidents=total_incidents,
        completed_incidents=completed_incidents,
        available_ambulances=available_ambulances,
        assigned_ambulances=assigned_ambulances,
        total_ambulances=total_ambulances,
        police_officers_notified=notified_officers,
        pending_police_acknowledgements=pending_acks,
        average_dispatch_response_seconds=round(avg_seconds, 1) if avg_seconds is not None else None,
        average_dispatch_response_formatted=formatted,
        demo_notice="Computed dynamically from PostgreSQL/PostGIS operational demo records.",
    )
