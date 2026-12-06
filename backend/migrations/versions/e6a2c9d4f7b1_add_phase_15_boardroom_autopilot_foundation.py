"""add phase 15 boardroom and autopilot foundation

Revision ID: e6a2c9d4f7b1
Revises: c3f8a1b2d4e6
"""
from alembic import op
import sqlalchemy as sa

revision = "e6a2c9d4f7b1"
down_revision = "c3f8a1b2d4e6"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("boardrooms",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(180), nullable=False), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("constitution_summary", sa.Text()), sa.Column("voting_rules", sa.JSON(), nullable=False),
        sa.Column("quorum_rules", sa.JSON(), nullable=False), sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("business_id", name="uq_boardroom_business"))
    op.create_index("ix_boardrooms_business_id", "boardrooms", ["business_id"])

    op.create_table("board_members",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("boardroom_id", sa.UUID(), nullable=False),
        sa.Column("business_id", sa.UUID(), nullable=False), sa.Column("user_id", sa.UUID()),
        sa.Column("ai_executive_id", sa.UUID()), sa.Column("participant_type", sa.String(16), nullable=False),
        sa.Column("name", sa.String(180), nullable=False), sa.Column("role", sa.String(64), nullable=False),
        sa.Column("status", sa.String(24), nullable=False), sa.Column("voting_eligible", sa.Boolean(), nullable=False),
        sa.Column("appointed_at", sa.DateTime(timezone=True)), sa.Column("term_end_at", sa.DateTime(timezone=True)),
        sa.Column("profile", sa.JSON(), nullable=False), sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["boardroom_id"], ["boardrooms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["ai_executive_id"], ["ai_executives.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("boardroom_id", "user_id", name="uq_board_member_user"))
    op.create_index("ix_board_members_boardroom_id", "board_members", ["boardroom_id"])
    op.create_index("ix_board_members_status", "board_members", ["boardroom_id", "status"])

    op.create_table("board_committees",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("boardroom_id", sa.UUID(), nullable=False),
        sa.Column("business_id", sa.UUID(), nullable=False), sa.Column("name", sa.String(180), nullable=False),
        sa.Column("purpose", sa.Text()), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("charter", sa.JSON(), nullable=False), sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["boardroom_id"], ["boardrooms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("boardroom_id", "name", name="uq_board_committee_name"))
    op.create_index("ix_board_committees_boardroom_id", "board_committees", ["boardroom_id"])

    op.create_table("board_governance_rules",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("boardroom_id", sa.UUID(), nullable=False),
        sa.Column("business_id", sa.UUID(), nullable=False), sa.Column("rule_type", sa.String(48), nullable=False),
        sa.Column("name", sa.String(180), nullable=False), sa.Column("configuration", sa.JSON(), nullable=False),
        sa.Column("source_reference", sa.String(255)), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["boardroom_id"], ["boardrooms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_board_governance_rules_boardroom_id", "board_governance_rules", ["boardroom_id"])
    op.create_index("ix_board_governance_rules_business_id", "board_governance_rules", ["business_id"])

    op.create_table("board_meetings",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("boardroom_id", sa.UUID(), nullable=False),
        sa.Column("business_id", sa.UUID(), nullable=False), sa.Column("communication_meeting_id", sa.UUID()),
        sa.Column("reference", sa.String(64), nullable=False), sa.Column("title", sa.String(180), nullable=False),
        sa.Column("meeting_type", sa.String(48), nullable=False), sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_at", sa.DateTime(timezone=True)), sa.Column("timezone_name", sa.String(64), nullable=False),
        sa.Column("venue", sa.String(255)), sa.Column("online_link", sa.String(255)),
        sa.Column("agenda", sa.JSON(), nullable=False), sa.Column("objectives", sa.Text()), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["boardroom_id"], ["boardrooms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["communication_meeting_id"], ["com_meetings.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("boardroom_id", "reference", name="uq_board_meeting_reference"))
    op.create_index("ix_board_meetings_boardroom_id", "board_meetings", ["boardroom_id"])
    op.create_index("ix_board_meetings_business_id", "board_meetings", ["business_id"])
    op.create_index("ix_board_meetings_schedule", "board_meetings", ["boardroom_id", "scheduled_at"])

    op.create_table("board_meeting_participants",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("meeting_id", sa.UUID(), nullable=False),
        sa.Column("member_id", sa.UUID(), nullable=False), sa.Column("rsvp_status", sa.String(24), nullable=False),
        sa.Column("attended", sa.Boolean()), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["meeting_id"], ["board_meetings.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["member_id"], ["board_members.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("meeting_id", "member_id", name="uq_board_meeting_participant"))
    op.create_index("ix_board_meeting_participants_meeting_id", "board_meeting_participants", ["meeting_id"])

    op.create_table("board_decisions",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("boardroom_id", sa.UUID(), nullable=False),
        sa.Column("business_id", sa.UUID(), nullable=False), sa.Column("meeting_id", sa.UUID()),
        sa.Column("reference", sa.String(64), nullable=False), sa.Column("title", sa.String(180), nullable=False),
        sa.Column("description", sa.Text(), nullable=False), sa.Column("category", sa.String(48), nullable=False),
        sa.Column("evidence", sa.JSON(), nullable=False), sa.Column("alternatives", sa.JSON(), nullable=False),
        sa.Column("ai_analysis", sa.JSON(), nullable=False), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("due_at", sa.DateTime(timezone=True)), sa.Column("human_decision", sa.Text()),
        sa.Column("decided_by_user_id", sa.UUID()), sa.Column("decided_at", sa.DateTime(timezone=True)),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["boardroom_id"], ["boardrooms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["meeting_id"], ["board_meetings.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["decided_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("boardroom_id", "reference", name="uq_board_decision_reference"))
    op.create_index("ix_board_decisions_boardroom_id", "board_decisions", ["boardroom_id"])
    op.create_index("ix_board_decisions_status", "board_decisions", ["boardroom_id", "status"])

    op.create_table("board_resolutions",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("boardroom_id", sa.UUID(), nullable=False),
        sa.Column("business_id", sa.UUID(), nullable=False), sa.Column("decision_id", sa.UUID()),
        sa.Column("reference", sa.String(64), nullable=False), sa.Column("title", sa.String(180), nullable=False),
        sa.Column("text", sa.Text(), nullable=False), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("approved_at", sa.DateTime(timezone=True)), sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["boardroom_id"], ["boardrooms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["decision_id"], ["board_decisions.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("boardroom_id", "reference", name="uq_board_resolution_reference"))
    op.create_index("ix_board_resolutions_boardroom_id", "board_resolutions", ["boardroom_id"])

    op.create_table("board_actions",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("boardroom_id", sa.UUID(), nullable=False),
        sa.Column("business_id", sa.UUID(), nullable=False), sa.Column("resolution_id", sa.UUID()),
        sa.Column("task_id", sa.UUID()), sa.Column("reference", sa.String(64), nullable=False),
        sa.Column("title", sa.String(180), nullable=False), sa.Column("description", sa.Text()),
        sa.Column("responsible_user_id", sa.UUID()), sa.Column("department_id", sa.UUID()),
        sa.Column("priority", sa.String(16), nullable=False), sa.Column("due_at", sa.DateTime(timezone=True)),
        sa.Column("status", sa.String(24), nullable=False), sa.Column("completion_evidence", sa.JSON(), nullable=False),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["boardroom_id"], ["boardrooms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["resolution_id"], ["board_resolutions.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["task_id"], ["bos_tasks.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["responsible_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["department_id"], ["business_departments.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("boardroom_id", "reference", name="uq_board_action_reference"))
    op.create_index("ix_board_actions_boardroom_id", "board_actions", ["boardroom_id"])
    op.create_index("ix_board_actions_status_due", "board_actions", ["boardroom_id", "status", "due_at"])

    op.create_table("board_documents",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("boardroom_id", sa.UUID(), nullable=False),
        sa.Column("business_id", sa.UUID(), nullable=False), sa.Column("title", sa.String(180), nullable=False),
        sa.Column("document_type", sa.String(48), nullable=False), sa.Column("classification", sa.String(24), nullable=False),
        sa.Column("content_reference", sa.String(255)), sa.Column("source_reference", sa.String(255)),
        sa.Column("status", sa.String(24), nullable=False), sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["boardroom_id"], ["boardrooms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_board_documents_boardroom_id", "board_documents", ["boardroom_id"])
    op.create_index("ix_board_documents_business_id", "board_documents", ["business_id"])
    op.create_index("ix_board_documents_class", "board_documents", ["boardroom_id", "classification"])

    op.create_table("autopilot_configs",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("mode", sa.String(24), nullable=False), sa.Column("authority_level", sa.Integer(), nullable=False),
        sa.Column("enabled_departments", sa.JSON(), nullable=False), sa.Column("enabled_executives", sa.JSON(), nullable=False),
        sa.Column("allowed_actions", sa.JSON(), nullable=False), sa.Column("approval_rules", sa.JSON(), nullable=False),
        sa.Column("spending_limits", sa.JSON(), nullable=False), sa.Column("execution_limits", sa.JSON(), nullable=False),
        sa.Column("emergency_suspended", sa.Boolean(), nullable=False), sa.Column("suspension_reason", sa.Text()),
        sa.Column("suspended_by_user_id", sa.UUID()), sa.Column("suspended_at", sa.DateTime(timezone=True)),
        sa.Column("updated_by_user_id", sa.UUID(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["suspended_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["updated_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("business_id", name="uq_autopilot_business"))
    op.create_index("ix_autopilot_configs_business_id", "autopilot_configs", ["business_id"])

    op.create_table("automation_rules",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(180), nullable=False), sa.Column("description", sa.Text()),
        sa.Column("trigger", sa.JSON(), nullable=False), sa.Column("conditions", sa.JSON(), nullable=False),
        sa.Column("action", sa.JSON(), nullable=False), sa.Column("schedule", sa.JSON(), nullable=False),
        sa.Column("risk_classification", sa.String(16), nullable=False), sa.Column("authority_level", sa.Integer(), nullable=False),
        sa.Column("approval_required", sa.Boolean(), nullable=False), sa.Column("execution_limits", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(24), nullable=False), sa.Column("test_mode", sa.Boolean(), nullable=False),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False), sa.Column("approved_by_user_id", sa.UUID()),
        sa.Column("approved_at", sa.DateTime(timezone=True)), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["approved_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("business_id", "name", name="uq_automation_rule_name"))
    op.create_index("ix_automation_rules_business_id", "automation_rules", ["business_id"])
    op.create_index("ix_automation_rules_status", "automation_rules", ["business_id", "status"])

    op.create_table("automation_executions",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("rule_id", sa.UUID()), sa.Column("idempotency_key", sa.String(128), nullable=False),
        sa.Column("trigger_snapshot", sa.JSON(), nullable=False), sa.Column("requested_action", sa.JSON(), nullable=False),
        sa.Column("permission_checks", sa.JSON(), nullable=False), sa.Column("approval_id", sa.UUID()),
        sa.Column("status", sa.String(24), nullable=False), sa.Column("result", sa.JSON()),
        sa.Column("error_details", sa.Text()), sa.Column("retry_count", sa.Integer(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True)), sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("actor_user_id", sa.UUID()), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["rule_id"], ["automation_rules.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["approval_id"], ["bos_approvals.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("business_id", "idempotency_key", name="uq_automation_execution_idempotency"))
    op.create_index("ix_automation_executions_business_id", "automation_executions", ["business_id"])
    op.create_index("ix_automation_executions_status", "automation_executions", ["business_id", "status"])

    op.create_table("autopilot_alerts",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("severity", sa.String(16), nullable=False), sa.Column("category", sa.String(48), nullable=False),
        sa.Column("title", sa.String(180), nullable=False), sa.Column("description", sa.Text(), nullable=False),
        sa.Column("evidence", sa.JSON(), nullable=False), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("acknowledged_by_user_id", sa.UUID()), sa.Column("acknowledged_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["acknowledged_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_autopilot_alerts_business_id", "autopilot_alerts", ["business_id"])
    op.create_index("ix_autopilot_alerts_status", "autopilot_alerts", ["business_id", "status"])


def downgrade():
    for table in ["autopilot_alerts", "automation_executions", "automation_rules", "autopilot_configs",
                  "board_documents", "board_actions", "board_resolutions", "board_decisions",
                  "board_meeting_participants", "board_meetings", "board_governance_rules",
                  "board_committees", "board_members", "boardrooms"]:
        op.drop_table(table)
