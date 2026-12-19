from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.core.config import get_settings
from app.database import Base, get_engine, get_session_factory
from app.models.domain import (
    Ambulance,
    DispatchRecord,
    Hospital,
    Incident,
    PoliceCheckpoint,
    PoliceNotification,
    PoliceOfficer,
    RouteRecord,
    User,
)
from app.models.types import linestring_wkt, point_wkt
from app.services.audit import record_audit_log
from app.services.geospatial import match_checkpoints_along_route
from app.services.osrm import calculate_route


# All six seeded police checkpoint officers have demo login accounts.
# Every account is a prototype credential; replace these with approved accounts
# before any real-world deployment.
ALLOWED_POLICE_DEMO_ACCOUNTS = {
    "police_naidu": ("OFF-042", "Officer P. Naidu"),
    "police_prasad": ("OFF-018", "Officer K. Prasad"),
    "police_teja": ("OFF-031", "Officer A. Teja"),
    "police_varma": ("OFF-055", "Officer R. Varma"),
    "police_babu": ("OFF-063", "Officer S. Babu"),
    "police_devi": ("OFF-071", "Officer M. Devi"),
}
DEMO_POLICE_PASSWORD = "ResQ@123"


def synchronize_demo_police_access(db: Session) -> None:
    """Provision all six demo police accounts and activate their checkpoints.

    This is intentionally idempotent and also runs against an existing
    PostgreSQL volume. Missing demo users are created; existing expected users
    are reactivated without changing their current password. Police users not
    listed in ALLOWED_POLICE_DEMO_ACCOUNTS remain inactive.
    """
    checkpoints = {item.id: item for item in db.query(PoliceCheckpoint).all()}
    officers = {item.id: item for item in db.query(PoliceOfficer).all()}

    # Disable any police account not explicitly included in the demo roster.
    for user in db.query(User).filter(User.role == "POLICE").all():
        user.is_active = False

    new_account_password_hash = None
    active_officer_ids = set()

    for username, (officer_id, full_name) in ALLOWED_POLICE_DEMO_ACCOUNTS.items():
        officer = officers.get(officer_id)
        if officer is None:
            raise RuntimeError(
                f"Cannot activate {username}: seeded police officer {officer_id} is missing."
            )

        checkpoint = checkpoints.get(officer.checkpoint_id)
        if checkpoint is None:
            raise RuntimeError(
                f"Cannot activate {username}: checkpoint {officer.checkpoint_id} is missing."
            )

        user = db.query(User).filter(User.username == username).one_or_none()
        if user is not None and user.role != "POLICE":
            raise RuntimeError(
                f"Cannot provision {username}: that username is already assigned to role {user.role}."
            )

        if user is None:
            if new_account_password_hash is None:
                new_account_password_hash = hash_password(DEMO_POLICE_PASSWORD)
            user = User(
                username=username,
                full_name=full_name,
                password_hash=new_account_password_hash,
                role="POLICE",
                police_officer_id=officer_id,
                is_active=True,
            )
            db.add(user)
        else:
            user.full_name = full_name
            user.police_officer_id = officer_id
            user.is_active = True

        officer.on_duty = True
        checkpoint.on_duty = True
        active_officer_ids.add(officer_id)

    # Keep officer and checkpoint status aligned with the active login roster.
    for officer in officers.values():
        officer.on_duty = officer.id in active_officer_ids

    for checkpoint in checkpoints.values():
        checkpoint.on_duty = any(
            officer.checkpoint_id == checkpoint.id
            and officer.id in active_officer_ids
            and officer.on_duty
            for officer in officers.values()
        )

    db.flush()

    # Remove notifications for accounts outside the active roster only.
    stale_notifications = db.query(PoliceNotification).filter(
        ~PoliceNotification.officer_id.in_(active_officer_ids)
    ).all()
    for notification in stale_notifications:
        db.delete(notification)

    db.flush()


def seed_database(db: Session, *, allow_osrm_network: bool = False) -> None:
    if db.query(User).first():
        synchronize_demo_police_access(db)
        db.commit()
        return

    now = datetime.now(timezone.utc)

    # 1. Ambulances (5 demo units around Vijayawada)
    ambulances_data = [
        ("AP-108-021", "ALS Unit 21", "ALS", "En route to accident", "R. Kumar", "Demo Radio Ch-21", 16.5190, 80.6380),
        ("AP-108-034", "BLS Unit 34", "BLS", "Available", "S. Reddy", "Demo Radio Ch-34", 16.4930, 80.6610),
        ("AP-108-016", "ALS Unit 16", "ALS", "Available", "M. Rao", "Demo Radio Ch-16", 16.5320, 80.6740),
        ("AP-108-045", "ALS Unit 45", "ALS", "Available", "K. Srinivas", "Demo Radio Ch-45", 16.5095, 80.6225),
        ("AP-108-052", "BLS Unit 52", "BLS", "Available", "V. Naidu", "Demo Radio Ch-52", 16.4890, 80.6420),
    ]
    for amb_id, unit_name, amb_type, status_val, driver, phone, lat, lon in ambulances_data:
        db.add(
            Ambulance(
                id=amb_id,
                unit_name=unit_name,
                ambulance_type=amb_type,
                status=status_val,
                driver_name=driver,
                driver_phone=phone,
                latitude=lat,
                longitude=lon,
                geom=point_wkt(lat, lon),
                is_demo_data=True,
            )
        )

    # 2. Hospitals (4 demo hospitals with simulated capacity labels)
    hospitals_data = [
        (
            "H-01",
            "Government General Hospital",
            "Gunadala, Vijayawada",
            16.5178,
            80.6682,
            "Trauma Bay · Emergency · ICU · Blood Bank",
            True,
            6,
            "DEMO: 6 ICU beds (simulated demo data)",
        ),
        (
            "H-02",
            "City Care Medical Centre",
            "NTR Circle, Vijayawada",
            16.5028,
            80.6542,
            "Emergency · ICU · Cardiac Care",
            True,
            4,
            "DEMO: 4 ICU beds (simulated demo data)",
        ),
        (
            "H-03",
            "Andhra Hospital",
            "Governorpet, Vijayawada",
            16.5105,
            80.6318,
            "Emergency · Surgery · Ortho Trauma",
            True,
            3,
            "DEMO: 3 ICU beds (simulated demo data)",
        ),
        (
            "H-04",
            "Pinnamaneni Polyclinic Demo Centre",
            "MG Road, Vijayawada",
            16.5041,
            80.6402,
            "Primary Emergency · Stabilization",
            False,
            2,
            "DEMO: 2 ICU beds (simulated demo data)",
        ),
    ]
    for h_id, name, addr, lat, lon, fac, trauma, icu, avail in hospitals_data:
        db.add(
            Hospital(
                id=h_id,
                name=name,
                address=addr,
                latitude=lat,
                longitude=lon,
                geom=point_wkt(lat, lon),
                emergency_facilities=fac,
                trauma_capable=trauma,
                icu_beds_demo=icu,
                availability_status=avail,
                is_demo_data=True,
            )
        )

    # 3. Police Checkpoints & Officers (6 checkpoints along Vijayawada corridors)
    checkpoints_data = [
        ("TP-042", "Checkpoint 04 · MG Road", "MG Road Corridor", 16.5122, 80.6432, True, "OFF-042", "Officer P. Naidu", "VJA-TP-042"),
        ("TP-018", "Checkpoint 07 · Benz Circle", "Benz Circle Junction", 16.5068, 80.6476, True, "OFF-018", "Officer K. Prasad", "VJA-TP-018"),
        ("TP-031", "Checkpoint 09 · NTR Circle", "NTR Circle Corridor", 16.5048, 80.6538, True, "OFF-031", "Officer A. Teja", "VJA-TP-031"),
        ("TP-055", "Checkpoint 11 · Ramavarappadu Ring", "NH-16 Ring Junction", 16.5145, 80.6648, True, "OFF-055", "Officer R. Varma", "VJA-TP-055"),
        ("TP-063", "Checkpoint 14 · Eluru Road", "Eluru Road Arterial", 16.5162, 80.6365, True, "OFF-063", "Officer S. Babu", "VJA-TP-063"),
        ("TP-071", "Checkpoint 18 · Auto Nagar Gate", "Auto Nagar Industrial Rd", 16.5015, 80.6660, True, "OFF-071", "Officer M. Devi", "VJA-TP-071"),
    ]
    for cp_id, cp_name, area, lat, lon, on_duty, off_id, off_name, badge in checkpoints_data:
        cp = PoliceCheckpoint(
            id=cp_id,
            name=cp_name,
            corridor_area=area,
            latitude=lat,
            longitude=lon,
            geom=point_wkt(lat, lon),
            on_duty=on_duty,
            is_demo_data=True,
        )
        db.add(cp)
        db.flush()
        db.add(
            PoliceOfficer(
                id=off_id,
                name=off_name,
                badge_number=badge,
                phone="Demo VHF Channel",
                on_duty=on_duty,
                checkpoint_id=cp_id,
                is_demo_data=True,
            )
        )

    db.flush()

    # 4. Demo Users (JWT accounts)
    pw_hash = hash_password("ResQ@123")
    dispatcher_user = User(
        username="dispatcher",
        full_name="Admin Desk (108/112 Coordinator)",
        password_hash=pw_hash,
        role="DISPATCHER",
    )
    db.add(dispatcher_user)
    db.add_all(
        [
            User(username="amb21", full_name="R. Kumar (ALS Unit 21)", password_hash=pw_hash, role="AMBULANCE", ambulance_id="AP-108-021"),
            User(username="amb34", full_name="S. Reddy (BLS Unit 34)", password_hash=pw_hash, role="AMBULANCE", ambulance_id="AP-108-034"),
            User(username="amb16", full_name="M. Rao (ALS Unit 16)", password_hash=pw_hash, role="AMBULANCE", ambulance_id="AP-108-016"),
            User(username="amb45", full_name="K. Srinivas (ALS Unit 45)", password_hash=pw_hash, role="AMBULANCE", ambulance_id="AP-108-045"),
            User(username="amb52", full_name="V. Naidu (BLS Unit 52)", password_hash=pw_hash, role="AMBULANCE", ambulance_id="AP-108-052"),
            User(username="police_naidu", full_name="Officer P. Naidu", password_hash=pw_hash, role="POLICE", police_officer_id="OFF-042"),
            User(username="police_prasad", full_name="Officer K. Prasad", password_hash=pw_hash, role="POLICE", police_officer_id="OFF-018"),
        ]
    )
    db.flush()
    synchronize_demo_police_access(db)

    # 5. Demo Incidents
    inc_active = Incident(
        id="RC-2026-0142",
        incident_type="Road collision",
        severity="High",
        priority="Immediate",
        location_name="Benz Circle, Vijayawada",
        latitude=16.5062,
        longitude=80.6480,
        geom=point_wkt(16.5062, 80.6480),
        report_source="108",
        description="DEMO: Two-wheeler and sedan collision near Benz Circle flyover approach. Entered by dispatcher from 108 call.",
        reported_at=now - timedelta(minutes=14),
        status="En route to accident",
        created_by_user_id=dispatcher_user.id,
    )
    inc_waiting = Incident(
        id="RC-2026-0141",
        incident_type="Pedestrian accident",
        severity="Critical",
        priority="Immediate",
        location_name="Auto Nagar Gate, Vijayawada",
        latitude=16.5005,
        longitude=80.6710,
        geom=point_wkt(16.5005, 80.6710),
        report_source="112",
        description="DEMO: Pedestrian struck near Auto Nagar commercial crossing. Awaiting dispatcher ambulance confirmation.",
        reported_at=now - timedelta(minutes=5),
        status="Reported",
        created_by_user_id=dispatcher_user.id,
    )
    inc_completed = Incident(
        id="RC-2026-0140",
        incident_type="Vehicle collision",
        severity="Medium",
        priority="Urgent",
        location_name="Governorpet, Vijayawada",
        latitude=16.5135,
        longitude=80.6295,
        geom=point_wkt(16.5135, 80.6295),
        report_source="108",
        description="DEMO: Minor junction collision; patient safely transferred to Andhra Hospital.",
        reported_at=now - timedelta(hours=2, minutes=20),
        status="Completed",
        created_by_user_id=dispatcher_user.id,
    )
    db.add_all([inc_active, inc_waiting, inc_completed])
    db.flush()

    # 6. Active Dispatch + Route + Police Notifications for RC-2026-0142
    dispatch_active = DispatchRecord(
        id="DSP-2026-0001",
        incident_id=inc_active.id,
        ambulance_id="AP-108-021",
        hospital_id="H-01",
        dispatched_by_user_id=dispatcher_user.id,
        response_stage="En route to accident",
        recommendation_reason="ALS capability matches High severity (Immediate priority); shortest ETA along MG Road corridor.",
        assigned_at=now - timedelta(minutes=11, seconds=12),
    )
    db.add(dispatch_active)
    db.flush()

    route_res = calculate_route(16.5190, 80.6380, 16.5062, 80.6480, allow_network=allow_osrm_network)
    route_rec = RouteRecord(
        dispatch_id=dispatch_active.id,
        route_phase="TO_ACCIDENT",
        is_active=True,
        distance_meters=route_res.distance_meters,
        duration_seconds=route_res.duration_seconds,
        routing_source=route_res.routing_source,
        fallback_reason=route_res.fallback_reason,
        coordinates_json=route_res.coordinates,
        geom=linestring_wkt(route_res.coordinates),
    )
    db.add(route_rec)
    db.flush()

    all_checkpoints = db.query(PoliceCheckpoint).filter(PoliceCheckpoint.on_duty.is_(True)).all()
    matched = match_checkpoints_along_route(
        route_coords_lat_lon=route_res.coordinates,
        total_duration_seconds=route_res.duration_seconds,
        checkpoints=all_checkpoints,
        corridor_radius_meters=get_settings().corridor_radius_meters,
    )

    seed_statuses = ["Clearing", "Acknowledged", "Pending"]
    active_demo_officer_ids = {
        user.police_officer_id
        for user in db.query(User).filter(
            User.role == "POLICE", User.is_active.is_(True), User.police_officer_id.isnot(None)
        ).all()
    }
    for idx, item in enumerate(matched):
        off = next(
            (officer for officer in item.checkpoint.officers
             if officer.on_duty and officer.id in active_demo_officer_ids),
            None,
        )
        if off is None:
            continue
        notif_status = seed_statuses[idx] if idx < len(seed_statuses) else "Pending"
        db.add(
            PoliceNotification(
                id=f"PN-{idx + 1:04d}",
                dispatch_id=dispatch_active.id,
                incident_id=inc_active.id,
                ambulance_id="AP-108-021",
                checkpoint_id=item.checkpoint.id,
                officer_id=off.id,
                route_id=route_rec.id,
                route_phase="TO_ACCIDENT",
                route_order=item.route_order,
                distance_to_route_meters=item.distance_to_route_meters,
                route_direction="ALS Unit 21 → Benz Circle, Vijayawada",
                eta_minutes=item.eta_minutes,
                hospital_destination="Government General Hospital",
                status=notif_status,
                acknowledged_at=now - timedelta(minutes=8) if notif_status != "Pending" else None,
                clearing_started_at=now - timedelta(minutes=5) if notif_status == "Clearing" else None,
            )
        )

    # 7. Completed Dispatch record for RC-2026-0140 (drives dynamic average dispatch metric)
    db.add(
        DispatchRecord(
            id="DSP-2026-0000",
            incident_id=inc_completed.id,
            ambulance_id="AP-108-034",
            hospital_id="H-03",
            dispatched_by_user_id=dispatcher_user.id,
            response_stage="Completed",
            recommendation_reason="BLS Unit 34 closest to Governorpet.",
            assigned_at=now - timedelta(hours=2, minutes=17, seconds=12),
            arrived_at_scene_at=now - timedelta(hours=2, minutes=9),
            patient_onboard_at=now - timedelta(hours=2, minutes=4),
            arrived_at_hospital_at=now - timedelta(hours=1, minutes=56),
            completed_at=now - timedelta(hours=1, minutes=52),
        )
    )

    record_audit_log(
        db,
        actor=dispatcher_user,
        action="DEMO_DATA_SEEDED",
        entity_type="system",
        entity_id="seed",
        details={"incidents": 3, "ambulances": 5, "hospitals": 4, "checkpoints": 6},
    )
    db.commit()


def main() -> None:
    engine = get_engine()
    Base.metadata.create_all(bind=engine)
    session_local = get_session_factory()
    with session_local() as db:
        seed_database(db, allow_osrm_network=True)
    print("ResQCorridor demo data seeded successfully.")


if __name__ == "__main__":
    main()
