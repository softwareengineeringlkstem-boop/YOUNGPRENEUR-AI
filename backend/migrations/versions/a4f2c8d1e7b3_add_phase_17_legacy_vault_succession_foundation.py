"""add phase 17 legacy vault succession foundation

Revision ID: a4f2c8d1e7b3
Revises: f7d5b3c1a9e2
"""
from alembic import op
import sqlalchemy as sa

revision = "a4f2c8d1e7b3"
down_revision = "f7d5b3c1a9e2"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("legacy_vaults",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(180), nullable=False), sa.Column("description", sa.Text()),
        sa.Column("status", sa.String(24), nullable=False), sa.Column("retention_policy", sa.JSON(), nullable=False),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("business_id", "name", name="uq_legacy_vault_name"))
    op.create_index("ix_legacy_vaults_business_id", "legacy_vaults", ["business_id"])

    op.create_table("legacy_documents",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("vault_id", sa.UUID(), nullable=False),
        sa.Column("business_id", sa.UUID(), nullable=False), sa.Column("bos_document_id", sa.UUID()),
        sa.Column("reference", sa.String(64), nullable=False), sa.Column("title", sa.String(180), nullable=False),
        sa.Column("category", sa.String(64), nullable=False), sa.Column("confidentiality", sa.String(32), nullable=False),
        sa.Column("status", sa.String(24), nullable=False), sa.Column("review_date", sa.DateTime(timezone=True)),
        sa.Column("expiry_date", sa.DateTime(timezone=True)), sa.Column("legal_hold", sa.Boolean(), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False), sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["vault_id"], ["legacy_vaults.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["bos_document_id"], ["bos_documents.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("vault_id", "reference", name="uq_legacy_document_reference"))
    op.create_index("ix_legacy_documents_vault_id", "legacy_documents", ["vault_id"])
    op.create_index("ix_legacy_documents_business_id", "legacy_documents", ["business_id"])
    op.create_index("ix_legacy_documents_confidentiality", "legacy_documents", ["vault_id", "confidentiality"])

    op.create_table("legacy_knowledge_entries",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("title", sa.String(180), nullable=False), sa.Column("description", sa.Text(), nullable=False),
        sa.Column("category", sa.String(64), nullable=False), sa.Column("owner_user_id", sa.UUID()),
        sa.Column("importance", sa.String(16), nullable=False), sa.Column("confidentiality", sa.String(32), nullable=False),
        sa.Column("source_references", sa.JSON(), nullable=False), sa.Column("transfer_status", sa.String(24), nullable=False),
        sa.Column("review_date", sa.DateTime(timezone=True)), sa.Column("verified_at", sa.DateTime(timezone=True)),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_legacy_knowledge_entries_business_id", "legacy_knowledge_entries", ["business_id"])
    op.create_index("ix_legacy_knowledge_category", "legacy_knowledge_entries", ["business_id", "category"])

    op.create_table("legacy_knowledge_dependencies",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("knowledge_entry_id", sa.UUID()), sa.Column("responsible_user_id", sa.UUID()),
        sa.Column("area", sa.String(180), nullable=False), sa.Column("documentation_status", sa.String(24), nullable=False),
        sa.Column("backup_count", sa.Integer(), nullable=False), sa.Column("business_impact", sa.String(16), nullable=False),
        sa.Column("mitigation", sa.Text()), sa.Column("review_date", sa.DateTime(timezone=True)),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["knowledge_entry_id"], ["legacy_knowledge_entries.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["responsible_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_legacy_knowledge_dependencies_business_id", "legacy_knowledge_dependencies", ["business_id"])

    op.create_table("legacy_milestones",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("title", sa.String(180), nullable=False), sa.Column("category", sa.String(64), nullable=False),
        sa.Column("event_date", sa.DateTime(timezone=True), nullable=False), sa.Column("description", sa.Text()),
        sa.Column("verified", sa.Boolean(), nullable=False), sa.Column("source_references", sa.JSON(), nullable=False),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_legacy_milestones_business_id", "legacy_milestones", ["business_id"])

    op.create_table("founder_legacy_profiles",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID()), sa.Column("display_name", sa.String(180), nullable=False),
        sa.Column("founding_story", sa.Text()), sa.Column("vision", sa.Text()),
        sa.Column("principles", sa.JSON(), nullable=False), sa.Column("lessons", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(24), nullable=False), sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("business_id", name="uq_founder_legacy_profile"))

    op.create_table("succession_plans",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(180), nullable=False), sa.Column("position", sa.String(180), nullable=False),
        sa.Column("current_holder_user_id", sa.UUID()), sa.Column("department_id", sa.UUID()),
        sa.Column("priority", sa.String(16), nullable=False), sa.Column("criticality", sa.String(16), nullable=False),
        sa.Column("reason", sa.Text()), sa.Column("planned_transition_at", sa.DateTime(timezone=True)),
        sa.Column("review_date", sa.DateTime(timezone=True)), sa.Column("readiness_status", sa.String(24), nullable=False),
        sa.Column("status", sa.String(24), nullable=False), sa.Column("approval_required", sa.Boolean(), nullable=False),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False), sa.Column("approved_by_user_id", sa.UUID()),
        sa.Column("approved_at", sa.DateTime(timezone=True)), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["current_holder_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["department_id"], ["business_departments.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["approved_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("business_id", "name", name="uq_succession_plan_name"))
    op.create_index("ix_succession_plans_business_id", "succession_plans", ["business_id"])
    op.create_index("ix_succession_plans_status", "succession_plans", ["business_id", "status"])

    op.create_table("succession_candidates",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("plan_id", sa.UUID(), nullable=False),
        sa.Column("business_id", sa.UUID(), nullable=False), sa.Column("candidate_user_id", sa.UUID()),
        sa.Column("employee_id", sa.UUID()), sa.Column("readiness_status", sa.String(24), nullable=False),
        sa.Column("assessment", sa.JSON(), nullable=False), sa.Column("development_gaps", sa.JSON(), nullable=False),
        sa.Column("consent_status", sa.String(24), nullable=False), sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["plan_id"], ["succession_plans.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["candidate_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["employee_id"], ["hr_employees.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_succession_candidates_plan_id", "succession_candidates", ["plan_id"])
    op.create_index("ix_succession_candidates_business_id", "succession_candidates", ["business_id"])

    op.create_table("ownership_succession_scenarios",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("title", sa.String(180), nullable=False), sa.Column("scenario_type", sa.String(48), nullable=False),
        sa.Column("proposed_structure", sa.JSON(), nullable=False), sa.Column("legal_review_status", sa.String(24), nullable=False),
        sa.Column("tax_review_status", sa.String(24), nullable=False), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("effective_date", sa.DateTime(timezone=True)), sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_ownership_succession_scenarios_business_id", "ownership_succession_scenarios", ["business_id"])

    op.create_table("legacy_key_person_risks",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("business_function", sa.String(180), nullable=False), sa.Column("responsible_user_id", sa.UUID()),
        sa.Column("criticality", sa.String(16), nullable=False), sa.Column("availability_risk", sa.String(16), nullable=False),
        sa.Column("documentation_status", sa.String(24), nullable=False), sa.Column("backup_count", sa.Integer(), nullable=False),
        sa.Column("risk_level", sa.String(16), nullable=False), sa.Column("mitigation", sa.Text()),
        sa.Column("review_date", sa.DateTime(timezone=True)), sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["responsible_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_legacy_key_person_risks_business_id", "legacy_key_person_risks", ["business_id"])
    op.create_index("ix_legacy_key_person_risk_level", "legacy_key_person_risks", ["business_id", "risk_level"])

    op.create_table("legacy_continuity_plans",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(180), nullable=False), sa.Column("scope", sa.Text()),
        sa.Column("critical_processes", sa.JSON(), nullable=False), sa.Column("recovery_objectives", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(24), nullable=False), sa.Column("last_tested_at", sa.DateTime(timezone=True)),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_legacy_continuity_plans_business_id", "legacy_continuity_plans", ["business_id"])

    op.create_table("legacy_backup_records",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("reference", sa.String(64), nullable=False), sa.Column("system_name", sa.String(180), nullable=False),
        sa.Column("backup_at", sa.DateTime(timezone=True), nullable=False), sa.Column("verification_status", sa.String(24), nullable=False),
        sa.Column("verified_at", sa.DateTime(timezone=True)), sa.Column("verified_by_user_id", sa.UUID()),
        sa.Column("evidence", sa.JSON(), nullable=False), sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["verified_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_legacy_backup_records_business_id", "legacy_backup_records", ["business_id"])

    op.create_table("legacy_emergency_access_requests",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("requester_user_id", sa.UUID(), nullable=False), sa.Column("requested_scope", sa.JSON(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("approved_by_user_id", sa.UUID()), sa.Column("expires_at", sa.DateTime(timezone=True)),
        sa.Column("activated_at", sa.DateTime(timezone=True)), sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["requester_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["approved_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_legacy_emergency_requests_business_id", "legacy_emergency_access_requests", ["business_id"])
    op.create_index("ix_legacy_emergency_status", "legacy_emergency_access_requests", ["business_id", "status"])

    op.create_table("legacy_readiness_snapshots",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("overall_status", sa.String(24), nullable=False), sa.Column("score", sa.Integer()),
        sa.Column("indicators", sa.JSON(), nullable=False), sa.Column("missing_data", sa.JSON(), nullable=False),
        sa.Column("calculated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_legacy_readiness_snapshots_business_id", "legacy_readiness_snapshots", ["business_id"])


def downgrade():
    for table in ["legacy_readiness_snapshots", "legacy_emergency_access_requests", "legacy_backup_records",
                  "legacy_continuity_plans", "legacy_key_person_risks", "ownership_succession_scenarios",
                  "succession_candidates", "succession_plans", "founder_legacy_profiles", "legacy_milestones",
                  "legacy_knowledge_dependencies", "legacy_knowledge_entries", "legacy_documents", "legacy_vaults"]:
        op.drop_table(table)
