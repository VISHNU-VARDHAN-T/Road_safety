from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.types import SpatialGeometry


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    ambulance_id: Mapped[str | None] = mapped_column(ForeignKey("ambulances.id"), nullable=True)
    police_officer_id: Mapped[str | None] = mapped_column(ForeignKey("police_officers.id"), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    __table_args__ = (
        CheckConstraint("role IN ('DISPATCHER', 'AMBULANCE', 'POLICE')", name="ck_users_role"),
    )

    ambulance = relationship("Ambulance", foreign_keys=[ambulance_id])
    police_officer = relationship("PoliceOfficer", foreign_keys=[police_officer_id])


class Incident(Base):
    __tablename__ = "incidents"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    incident_type: Mapped[str] = mapped_column(String(80), nullable=False)
    severity: Mapped[str] = mapped_column(String(24), nullable=False)
    priority: Mapped[str] = mapped_column(String(24), nullable=False)
    location_name: Mapped[str] = mapped_column(String(255), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    geom: Mapped[str | None] = mapped_column(SpatialGeometry("POINT", 4326), nullable=True)
    report_source: Mapped[str] = mapped_column(String(16), nullable=False, default="108")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    reported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="Reported", index=True)
    created_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    __table_args__ = (
        CheckConstraint("report_source IN ('108', '112')", name="ck_incident_report_source"),
        CheckConstraint("severity IN ('Critical', 'High', 'Medium', 'Low')", name="ck_incident_severity"),
        CheckConstraint("priority IN ('Immediate', 'Urgent', 'Routine')", name="ck_incident_priority"),
    )

    dispatches = relationship("DispatchRecord", back_populates="incident", order_by="DispatchRecord.assigned_at.desc()")


class Ambulance(Base):
    __tablename__ = "ambulances"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    unit_name: Mapped[str] = mapped_column(String(80), nullable=False)
    ambulance_type: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="Available", index=True)
    driver_name: Mapped[str] = mapped_column(String(100), nullable=False)
    driver_phone: Mapped[str] = mapped_column(String(32), nullable=False, default="Demo unit contact")
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    geom: Mapped[str | None] = mapped_column(SpatialGeometry("POINT", 4326), nullable=True)
    is_demo_data: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    __table_args__ = (
        CheckConstraint("ambulance_type IN ('ALS', 'BLS')", name="ck_ambulance_type"),
    )

    dispatches = relationship("DispatchRecord", back_populates="ambulance")


class Hospital(Base):
    __tablename__ = "hospitals"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(140), nullable=False)
    address: Mapped[str] = mapped_column(String(255), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    geom: Mapped[str | None] = mapped_column(SpatialGeometry("POINT", 4326), nullable=True)
    emergency_facilities: Mapped[str] = mapped_column(String(255), nullable=False)
    trauma_capable: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    icu_beds_demo: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    availability_status: Mapped[str] = mapped_column(String(120), nullable=False)
    is_demo_data: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class PoliceCheckpoint(Base):
    __tablename__ = "police_checkpoints"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(140), nullable=False)
    corridor_area: Mapped[str] = mapped_column(String(140), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    geom: Mapped[str | None] = mapped_column(SpatialGeometry("POINT", 4326), nullable=True)
    on_duty: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_demo_data: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    officers = relationship("PoliceOfficer", back_populates="checkpoint")


class PoliceOfficer(Base):
    __tablename__ = "police_officers"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    badge_number: Mapped[str] = mapped_column(String(40), nullable=False)
    phone: Mapped[str] = mapped_column(String(32), nullable=False, default="Demo radio channel")
    on_duty: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    checkpoint_id: Mapped[str] = mapped_column(ForeignKey("police_checkpoints.id"), nullable=False, index=True)
    is_demo_data: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    checkpoint = relationship("PoliceCheckpoint", back_populates="officers")


class DispatchRecord(Base):
    __tablename__ = "dispatch_records"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    incident_id: Mapped[str] = mapped_column(ForeignKey("incidents.id"), nullable=False, index=True)
    ambulance_id: Mapped[str] = mapped_column(ForeignKey("ambulances.id"), nullable=False, index=True)
    hospital_id: Mapped[str | None] = mapped_column(ForeignKey("hospitals.id"), nullable=True, index=True)
    dispatched_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    response_stage: Mapped[str] = mapped_column(String(40), nullable=False, default="Assigned", index=True)
    recommendation_reason: Mapped[str] = mapped_column(Text, nullable=False, default="")
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    arrived_at_scene_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    patient_onboard_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    arrived_at_hospital_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    incident = relationship("Incident", back_populates="dispatches")
    ambulance = relationship("Ambulance", back_populates="dispatches")
    hospital = relationship("Hospital")
    routes = relationship("RouteRecord", back_populates="dispatch", order_by="RouteRecord.created_at.desc()")
    police_notifications = relationship(
        "PoliceNotification", back_populates="dispatch", order_by="PoliceNotification.route_order.asc()"
    )


class RouteRecord(Base):
    __tablename__ = "routes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dispatch_id: Mapped[str] = mapped_column(ForeignKey("dispatch_records.id"), nullable=False, index=True)
    route_phase: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    distance_meters: Mapped[float] = mapped_column(Float, nullable=False)
    duration_seconds: Mapped[float] = mapped_column(Float, nullable=False)
    routing_source: Mapped[str] = mapped_column(String(32), nullable=False, default="OSRM")
    fallback_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    coordinates_json: Mapped[list] = mapped_column(JSON, nullable=False)
    geom: Mapped[str | None] = mapped_column(SpatialGeometry("LINESTRING", 4326), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    __table_args__ = (
        CheckConstraint("route_phase IN ('TO_ACCIDENT', 'TO_HOSPITAL')", name="ck_route_phase"),
    )

    dispatch = relationship("DispatchRecord", back_populates="routes")


class PoliceNotification(Base):
    __tablename__ = "police_notifications"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    dispatch_id: Mapped[str] = mapped_column(ForeignKey("dispatch_records.id"), nullable=False, index=True)
    incident_id: Mapped[str] = mapped_column(ForeignKey("incidents.id"), nullable=False, index=True)
    ambulance_id: Mapped[str] = mapped_column(ForeignKey("ambulances.id"), nullable=False, index=True)
    checkpoint_id: Mapped[str] = mapped_column(ForeignKey("police_checkpoints.id"), nullable=False, index=True)
    officer_id: Mapped[str] = mapped_column(ForeignKey("police_officers.id"), nullable=False, index=True)
    route_id: Mapped[int] = mapped_column(ForeignKey("routes.id"), nullable=False)
    route_phase: Mapped[str] = mapped_column(String(24), nullable=False)
    route_order: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    distance_to_route_meters: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    route_direction: Mapped[str] = mapped_column(String(200), nullable=False)
    eta_minutes: Mapped[float] = mapped_column(Float, nullable=False)
    hospital_destination: Mapped[str | None] = mapped_column(String(160), nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="Pending", index=True)
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    clearing_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cleared_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint(
            "dispatch_id",
            "route_phase",
            "checkpoint_id",
            name="uq_police_notif_dispatch_phase_checkpoint",
        ),
        CheckConstraint(
            "status IN ('Pending', 'Acknowledged', 'Clearing', 'Cleared', 'Unable to clear')",
            name="ck_police_notif_status",
        ),
        CheckConstraint(
            "route_phase IN ('TO_ACCIDENT', 'TO_HOSPITAL')",
            name="ck_police_notif_route_phase",
        ),
    )

    dispatch = relationship("DispatchRecord", back_populates="police_notifications")
    incident = relationship("Incident")
    ambulance = relationship("Ambulance")
    checkpoint = relationship("PoliceCheckpoint")
    officer = relationship("PoliceOfficer")
    route = relationship("RouteRecord")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    actor_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    actor_role: Mapped[str] = mapped_column(String(24), nullable=False, default="SYSTEM")
    action: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(40), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(64), nullable=False)
    details_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
