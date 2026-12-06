"""add phase 20 launch readiness foundation

Revision ID: d1e2f3a4b5c6
Revises: c9d8e6f1a2b4
"""
from alembic import op
import sqlalchemy as sa

revision = "d1e2f3a4b5c6"
down_revision = "c9d8e6f1a2b4"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("production_readiness_checks",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("category", sa.String(48), nullable=False),
        sa.Column("name", sa.String(180), nullable=False),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("evidence", sa.JSON(), nullable=False),
        sa.Column("reviewed_by_user_id", sa.UUID()),
        sa.Column("checked_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["reviewed_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_production_readiness_category_status", "production_readiness_checks", ["category", "status"])

    op.create_table("release_records",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("version", sa.String(64), nullable=False),
        sa.Column("environment", sa.String(24), nullable=False),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("migration_head", sa.String(64)),
        sa.Column("notes", sa.Text()),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))

    op.create_table("incident_records",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("title", sa.String(180), nullable=False),
        sa.Column("severity", sa.String(16), nullable=False),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("affected_services", sa.JSON(), nullable=False),
        sa.Column("assigned_user_id", sa.UUID()),
        sa.Column("timeline", sa.JSON(), nullable=False),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True)),
        sa.ForeignKeyConstraint(["assigned_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_incident_records_status_severity", "incident_records", ["status", "severity"])


def downgrade():
    op.drop_table("incident_records")
    op.drop_table("release_records")
    op.drop_table("production_readiness_checks")
