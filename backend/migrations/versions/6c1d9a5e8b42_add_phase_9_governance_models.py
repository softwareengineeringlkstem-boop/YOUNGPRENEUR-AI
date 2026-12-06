"""add phase 9 governance, forms, settings and announcements tables

Revision ID: 6c1d9a5e8b42
Revises: 1e09af34541e
Create Date: 2026-12-05 00:00:00.000000
"""
from alembic import op
from sqlalchemy import Text
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "6c1d9a5e8b42"
down_revision = "1e09af34541e"
branch_labels = None
depends_on = None

JSON_VARIANT = sa.JSON().with_variant(postgresql.JSONB(astext_type=Text()), "postgresql")


def upgrade():
    op.create_table("bos_business_settings",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("working_days", JSON_VARIANT, nullable=False),
        sa.Column("working_hours", JSON_VARIANT, nullable=False),
        sa.Column("approval_settings", JSON_VARIANT, nullable=False),
        sa.Column("notification_preferences", JSON_VARIANT, nullable=False),
        sa.Column("document_numbering", JSON_VARIANT, nullable=False),
        sa.Column("reporting_preferences", JSON_VARIANT, nullable=False),
        sa.Column("updated_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["updated_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("business_id"))

    op.create_table("bos_form_definitions",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("title", sa.String(180), nullable=False), sa.Column("description", sa.Text(), nullable=True),
        sa.Column("fields", JSON_VARIANT, nullable=False), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    with op.batch_alter_table("bos_form_definitions") as batch:
        batch.create_index("ix_bos_form_definitions_business_id", ["business_id"])

    op.create_table("bos_form_submissions",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("form_id", sa.UUID(), nullable=False), sa.Column("submitted_by_user_id", sa.UUID(), nullable=False),
        sa.Column("responses", JSON_VARIANT, nullable=False), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("review_notes", sa.Text(), nullable=True), sa.Column("reviewed_by_user_id", sa.UUID(), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["form_id"], ["bos_form_definitions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["reviewed_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["submitted_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    with op.batch_alter_table("bos_form_submissions") as batch:
        batch.create_index("ix_bos_form_submissions_business_id", ["business_id"])
        batch.create_index("ix_bos_form_submissions_form_id", ["form_id"])

    op.create_table("bos_policies",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("title", sa.String(180), nullable=False), sa.Column("policy_number", sa.String(64), nullable=True),
        sa.Column("description", sa.Text(), nullable=True), sa.Column("scope", sa.Text(), nullable=True),
        sa.Column("owner_user_id", sa.UUID(), nullable=True), sa.Column("effective_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("review_date", sa.DateTime(timezone=True), nullable=True), sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(24), nullable=False), sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    with op.batch_alter_table("bos_policies") as batch:
        batch.create_index("ix_bos_policies_business_id", ["business_id"])

    op.create_table("bos_announcements",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("department_id", sa.UUID(), nullable=True), sa.Column("title", sa.String(180), nullable=False),
        sa.Column("message", sa.Text(), nullable=False), sa.Column("priority", sa.String(16), nullable=False),
        sa.Column("audience", sa.String(32), nullable=False), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("publish_at", sa.DateTime(timezone=True), nullable=True), sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["department_id"], ["business_departments.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    with op.batch_alter_table("bos_announcements") as batch:
        batch.create_index("ix_bos_announcements_business_id", ["business_id"])

    op.create_table("bos_announcement_reads",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("announcement_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False), sa.Column("read_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["announcement_id"], ["bos_announcements.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"), sa.PrimaryKeyConstraint("id"))
    with op.batch_alter_table("bos_announcement_reads") as batch:
        batch.create_index("ix_bos_announcement_reads_announcement_id", ["announcement_id"])
        batch.create_index("ix_bos_announcement_reads_user_id", ["user_id"])

    op.create_table("bos_ai_action_proposals",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("requested_by_user_id", sa.UUID(), nullable=False), sa.Column("action_type", sa.String(64), nullable=False),
        sa.Column("payload", JSON_VARIANT, nullable=False), sa.Column("rationale", sa.Text(), nullable=True),
        sa.Column("status", sa.String(24), nullable=False), sa.Column("reviewed_by_user_id", sa.UUID(), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["requested_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["reviewed_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"))
    with op.batch_alter_table("bos_ai_action_proposals") as batch:
        batch.create_index("ix_bos_ai_action_proposals_business_id", ["business_id"])


def downgrade():
    op.drop_table("bos_ai_action_proposals")
    op.drop_table("bos_announcement_reads")
    op.drop_table("bos_announcements")
    op.drop_table("bos_policies")
    op.drop_table("bos_form_submissions")
    op.drop_table("bos_form_definitions")
    op.drop_table("bos_business_settings")
