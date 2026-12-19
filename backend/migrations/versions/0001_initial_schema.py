"""Initial ResQCorridor schema with PostGIS spatial columns

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-16 12:15:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from app.models.types import SpatialGeometry

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS postgis")

    op.create_table(
        "ambulances",
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("unit_name", sa.String(length=80), nullable=False),
        sa.Column("ambulance_type", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("driver_name", sa.String(length=100), nullable=False),
        sa.Column("driver_phone", sa.String(length=32), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("geom", SpatialGeometry("POINT", 4326), nullable=True),
        sa.Column("is_demo_data", sa.Boolean(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("ambulance_type IN ('ALS', 'BLS')", name="ck_ambulance_type"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_ambulances_status"), "ambulances", ["status"], unique=False)

    op.create_table(
        "hospitals",
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=140), nullable=False),
        sa.Column("address", sa.String(length=255), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("geom", SpatialGeometry("POINT", 4326), nullable=True),
        sa.Column("emergency_facilities", sa.String(length=255), nullable=False),
        sa.Column("trauma_capable", sa.Boolean(), nullable=False),
        sa.Column("icu_beds_demo", sa.Integer(), nullable=False),
        sa.Column("availability_status", sa.String(length=120), nullable=False),
        sa.Column("is_demo_data", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "police_checkpoints",
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=140), nullable=False),
        sa.Column("corridor_area", sa.String(length=140), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("geom", SpatialGeometry("POINT", 4326), nullable=True),
        sa.Column("on_duty", sa.Boolean(), nullable=False),
        sa.Column("is_demo_data", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "police_officers",
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("badge_number", sa.String(length=40), nullable=False),
        sa.Column("phone", sa.String(length=32), nullable=False),
        sa.Column("on_duty", sa.Boolean(), nullable=False),
        sa.Column("checkpoint_id", sa.String(length=32), nullable=False),
        sa.Column("is_demo_data", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["checkpoint_id"], ["police_checkpoints.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_police_officers_checkpoint_id"), "police_officers", ["checkpoint_id"], unique=False)

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("username", sa.String(length=80), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=24), nullable=False),
        sa.Column("ambulance_id", sa.String(length=32), nullable=True),
        sa.Column("police_officer_id", sa.String(length=32), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("role IN ('DISPATCHER', 'AMBULANCE', 'POLICE')", name="ck_users_role"),
        sa.ForeignKeyConstraint(["ambulance_id"], ["ambulances.id"]),
        sa.ForeignKeyConstraint(["police_officer_id"], ["police_officers.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_users_role"), "users", ["role"], unique=False)
    op.create_index(op.f("ix_users_username"), "users", ["username"], unique=True)

    op.create_table(
        "incidents",
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("incident_type", sa.String(length=80), nullable=False),
        sa.Column("severity", sa.String(length=24), nullable=False),
        sa.Column("priority", sa.String(length=24), nullable=False),
        sa.Column("location_name", sa.String(length=255), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("geom", SpatialGeometry("POINT", 4326), nullable=True),
        sa.Column("report_source", sa.String(length=16), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("reported_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("created_by_user_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("priority IN ('Immediate', 'Urgent', 'Routine')", name="ck_incident_priority"),
        sa.CheckConstraint("report_source IN ('108', '112')", name="ck_incident_report_source"),
        sa.CheckConstraint("severity IN ('Critical', 'High', 'Medium', 'Low')", name="ck_incident_severity"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_incidents_status"), "incidents", ["status"], unique=False)

    op.create_table(
        "dispatch_records",
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("incident_id", sa.String(length=32), nullable=False),
        sa.Column("ambulance_id", sa.String(length=32), nullable=False),
        sa.Column("hospital_id", sa.String(length=32), nullable=True),
        sa.Column("dispatched_by_user_id", sa.Integer(), nullable=True),
        sa.Column("response_stage", sa.String(length=40), nullable=False),
        sa.Column("recommendation_reason", sa.Text(), nullable=False),
        sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("arrived_at_scene_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("patient_onboard_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("arrived_at_hospital_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["ambulance_id"], ["ambulances.id"]),
        sa.ForeignKeyConstraint(["dispatched_by_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["hospital_id"], ["hospitals.id"]),
        sa.ForeignKeyConstraint(["incident_id"], ["incidents.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_dispatch_records_ambulance_id"), "dispatch_records", ["ambulance_id"], unique=False)
    op.create_index(op.f("ix_dispatch_records_hospital_id"), "dispatch_records", ["hospital_id"], unique=False)
    op.create_index(op.f("ix_dispatch_records_incident_id"), "dispatch_records", ["incident_id"], unique=False)
    op.create_index(op.f("ix_dispatch_records_response_stage"), "dispatch_records", ["response_stage"], unique=False)

    op.create_table(
        "routes",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("dispatch_id", sa.String(length=32), nullable=False),
        sa.Column("route_phase", sa.String(length=24), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("distance_meters", sa.Float(), nullable=False),
        sa.Column("duration_seconds", sa.Float(), nullable=False),
        sa.Column("routing_source", sa.String(length=32), nullable=False),
        sa.Column("fallback_reason", sa.Text(), nullable=True),
        sa.Column("coordinates_json", sa.JSON(), nullable=False),
        sa.Column("geom", SpatialGeometry("LINESTRING", 4326), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("route_phase IN ('TO_ACCIDENT', 'TO_HOSPITAL')", name="ck_route_phase"),
        sa.ForeignKeyConstraint(["dispatch_id"], ["dispatch_records.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_routes_dispatch_id"), "routes", ["dispatch_id"], unique=False)
    op.create_index(op.f("ix_routes_route_phase"), "routes", ["route_phase"], unique=False)

    op.create_table(
        "police_notifications",
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("dispatch_id", sa.String(length=32), nullable=False),
        sa.Column("incident_id", sa.String(length=32), nullable=False),
        sa.Column("ambulance_id", sa.String(length=32), nullable=False),
        sa.Column("checkpoint_id", sa.String(length=32), nullable=False),
        sa.Column("officer_id", sa.String(length=32), nullable=False),
        sa.Column("route_id", sa.Integer(), nullable=False),
        sa.Column("route_phase", sa.String(length=24), nullable=False),
        sa.Column("route_order", sa.Integer(), nullable=False),
        sa.Column("distance_to_route_meters", sa.Float(), nullable=False),
        sa.Column("route_direction", sa.String(length=200), nullable=False),
        sa.Column("eta_minutes", sa.Float(), nullable=False),
        sa.Column("hospital_destination", sa.String(length=160), nullable=True),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("clearing_started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cleared_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("route_phase IN ('TO_ACCIDENT', 'TO_HOSPITAL')", name="ck_police_notif_route_phase"),
        sa.CheckConstraint("status IN ('Pending', 'Acknowledged', 'Clearing', 'Cleared')", name="ck_police_notif_status"),
        sa.ForeignKeyConstraint(["ambulance_id"], ["ambulances.id"]),
        sa.ForeignKeyConstraint(["checkpoint_id"], ["police_checkpoints.id"]),
        sa.ForeignKeyConstraint(["dispatch_id"], ["dispatch_records.id"]),
        sa.ForeignKeyConstraint(["incident_id"], ["incidents.id"]),
        sa.ForeignKeyConstraint(["officer_id"], ["police_officers.id"]),
        sa.ForeignKeyConstraint(["route_id"], ["routes.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("dispatch_id", "route_phase", "checkpoint_id", name="uq_police_notif_dispatch_phase_checkpoint"),
    )
    op.create_index(op.f("ix_police_notifications_ambulance_id"), "police_notifications", ["ambulance_id"], unique=False)
    op.create_index(op.f("ix_police_notifications_checkpoint_id"), "police_notifications", ["checkpoint_id"], unique=False)
    op.create_index(op.f("ix_police_notifications_dispatch_id"), "police_notifications", ["dispatch_id"], unique=False)
    op.create_index(op.f("ix_police_notifications_incident_id"), "police_notifications", ["incident_id"], unique=False)
    op.create_index(op.f("ix_police_notifications_officer_id"), "police_notifications", ["officer_id"], unique=False)
    op.create_index(op.f("ix_police_notifications_status"), "police_notifications", ["status"], unique=False)

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("actor_user_id", sa.Integer(), nullable=True),
        sa.Column("actor_role", sa.String(length=24), nullable=False),
        sa.Column("action", sa.String(length=80), nullable=False),
        sa.Column("entity_type", sa.String(length=40), nullable=False),
        sa.Column("entity_id", sa.String(length=64), nullable=False),
        sa.Column("details_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_audit_logs_action"), "audit_logs", ["action"], unique=False)

    # SpatialGeometry is a TypeDecorator wrapper, so create PostGIS GiST indexes explicitly.
    if bind.dialect.name == "postgresql":
        op.create_index("idx_ambulances_geom", "ambulances", ["geom"], postgresql_using="gist")
        op.create_index("idx_hospitals_geom", "hospitals", ["geom"], postgresql_using="gist")
        op.create_index("idx_police_checkpoints_geom", "police_checkpoints", ["geom"], postgresql_using="gist")
        op.create_index("idx_incidents_geom", "incidents", ["geom"], postgresql_using="gist")
        op.create_index("idx_routes_geom", "routes", ["geom"], postgresql_using="gist")


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.drop_index("idx_routes_geom", table_name="routes")
        op.drop_index("idx_incidents_geom", table_name="incidents")
        op.drop_index("idx_police_checkpoints_geom", table_name="police_checkpoints")
        op.drop_index("idx_hospitals_geom", table_name="hospitals")
        op.drop_index("idx_ambulances_geom", table_name="ambulances")
    op.drop_index(op.f("ix_audit_logs_action"), table_name="audit_logs")
    op.drop_table("audit_logs")
    op.drop_index(op.f("ix_police_notifications_status"), table_name="police_notifications")
    op.drop_index(op.f("ix_police_notifications_officer_id"), table_name="police_notifications")
    op.drop_index(op.f("ix_police_notifications_incident_id"), table_name="police_notifications")
    op.drop_index(op.f("ix_police_notifications_dispatch_id"), table_name="police_notifications")
    op.drop_index(op.f("ix_police_notifications_checkpoint_id"), table_name="police_notifications")
    op.drop_index(op.f("ix_police_notifications_ambulance_id"), table_name="police_notifications")
    op.drop_table("police_notifications")
    op.drop_index(op.f("ix_routes_route_phase"), table_name="routes")
    op.drop_index(op.f("ix_routes_dispatch_id"), table_name="routes")
    op.drop_table("routes")
    op.drop_index(op.f("ix_dispatch_records_response_stage"), table_name="dispatch_records")
    op.drop_index(op.f("ix_dispatch_records_incident_id"), table_name="dispatch_records")
    op.drop_index(op.f("ix_dispatch_records_hospital_id"), table_name="dispatch_records")
    op.drop_index(op.f("ix_dispatch_records_ambulance_id"), table_name="dispatch_records")
    op.drop_table("dispatch_records")
    op.drop_index(op.f("ix_incidents_status"), table_name="incidents")
    op.drop_table("incidents")
    op.drop_index(op.f("ix_users_username"), table_name="users")
    op.drop_index(op.f("ix_users_role"), table_name="users")
    op.drop_table("users")
    op.drop_index(op.f("ix_police_officers_checkpoint_id"), table_name="police_officers")
    op.drop_table("police_officers")
    op.drop_table("police_checkpoints")
    op.drop_table("hospitals")
    op.drop_index(op.f("ix_ambulances_status"), table_name="ambulances")
    op.drop_table("ambulances")
