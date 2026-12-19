"""allow unable-to-clear police notification state

Revision ID: 0002_unable_to_clear
Revises: 0001_initial_schema
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_unable_to_clear"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None

def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.drop_constraint("ck_police_notif_status", "police_notifications", type_="check")
        op.create_check_constraint(
            "ck_police_notif_status", "police_notifications",
            "status IN ('Pending', 'Acknowledged', 'Clearing', 'Cleared', 'Unable to clear')",
        )

def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("UPDATE police_notifications SET status='Pending' WHERE status='Unable to clear'")
        op.drop_constraint("ck_police_notif_status", "police_notifications", type_="check")
        op.create_check_constraint(
            "ck_police_notif_status", "police_notifications",
            "status IN ('Pending', 'Acknowledged', 'Clearing', 'Cleared')",
        )
