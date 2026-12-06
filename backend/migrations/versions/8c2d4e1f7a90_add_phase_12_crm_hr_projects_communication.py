"""add phase 12 crm hr projects communication

Revision ID: 8c2d4e1f7a90
Revises: 7f3a2c1d9e80
"""
from alembic import op
import sqlalchemy as sa

revision = "8c2d4e1f7a90"
down_revision = "7f3a2c1d9e80"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("crm_leads",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(180), nullable=False), sa.Column("company_name", sa.String(180)),
        sa.Column("email", sa.String(320)), sa.Column("phone", sa.String(32)),
        sa.Column("source", sa.String(32), nullable=False), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("owner_user_id", sa.UUID()), sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_crm_leads_business_id", "crm_leads", ["business_id"])

    op.create_table("crm_customers",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("lead_id", sa.UUID()), sa.Column("name", sa.String(180), nullable=False),
        sa.Column("email", sa.String(320)), sa.Column("phone", sa.String(32)),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["lead_id"], ["crm_leads.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_crm_customers_business_id", "crm_customers", ["business_id"])

    op.create_table("crm_opportunities",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("customer_id", sa.UUID()), sa.Column("title", sa.String(180), nullable=False),
        sa.Column("amount", sa.Numeric(18,4), nullable=False), sa.Column("stage", sa.String(32), nullable=False),
        sa.Column("probability", sa.Integer(), nullable=False), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["customer_id"], ["crm_customers.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_crm_opportunities_business_id", "crm_opportunities", ["business_id"])

    op.create_table("crm_interactions",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("customer_id", sa.UUID()), sa.Column("lead_id", sa.UUID()),
        sa.Column("interaction_type", sa.String(32), nullable=False), sa.Column("subject", sa.String(180), nullable=False),
        sa.Column("notes", sa.Text()), sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["customer_id"], ["crm_customers.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["lead_id"], ["crm_leads.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_crm_interactions_business_id", "crm_interactions", ["business_id"])

    op.create_table("hr_employees",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID()), sa.Column("department_id", sa.UUID()),
        sa.Column("employee_number", sa.String(32), nullable=False), sa.Column("full_name", sa.String(180), nullable=False),
        sa.Column("email", sa.String(320)), sa.Column("job_title", sa.String(180)),
        sa.Column("employment_type", sa.String(32), nullable=False), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["department_id"], ["business_departments.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("business_id", "employee_number", name="uq_hr_employee_number"))
    op.create_index("ix_hr_employees_business_id", "hr_employees", ["business_id"])

    op.create_table("hr_vacancies",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("title", sa.String(180), nullable=False), sa.Column("department_id", sa.UUID()),
        sa.Column("description", sa.Text()), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["department_id"], ["business_departments.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_hr_vacancies_business_id", "hr_vacancies", ["business_id"])

    op.create_table("hr_leave_requests",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("employee_id", sa.UUID(), nullable=False), sa.Column("leave_type", sa.String(32), nullable=False),
        sa.Column("start_date", sa.DateTime(timezone=True), nullable=False), sa.Column("end_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reason", sa.Text()), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("decided_by_user_id", sa.UUID()), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["employee_id"], ["hr_employees.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["decided_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_hr_leave_requests_business_id", "hr_leave_requests", ["business_id"])

    op.create_table("hr_job_applications",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("vacancy_id", sa.UUID(), nullable=False), sa.Column("applicant_name", sa.String(180), nullable=False),
        sa.Column("applicant_email", sa.String(320)), sa.Column("stage", sa.String(32), nullable=False),
        sa.Column("status", sa.String(24), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["vacancy_id"], ["hr_vacancies.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_hr_job_applications_business_id", "hr_job_applications", ["business_id"])

    op.create_table("pm_projects",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("code", sa.String(32), nullable=False), sa.Column("name", sa.String(180), nullable=False),
        sa.Column("description", sa.Text()), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("owner_user_id", sa.UUID()), sa.Column("start_date", sa.DateTime(timezone=True)),
        sa.Column("end_date", sa.DateTime(timezone=True)), sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("business_id", "code", name="uq_pm_project_code"))
    op.create_index("ix_pm_projects_business_id", "pm_projects", ["business_id"])

    op.create_table("pm_project_members",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("project_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False), sa.Column("role", sa.String(32), nullable=False),
        sa.Column("status", sa.String(16), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["pm_projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("project_id", "user_id", name="uq_pm_project_member"))
    op.create_index("ix_pm_project_members_project_id", "pm_project_members", ["project_id"])

    for table, extra in [
        ("pm_milestones", [sa.Column("title", sa.String(180), nullable=False), sa.Column("due_date", sa.DateTime(timezone=True)), sa.Column("status", sa.String(24), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False)]),
        ("pm_risks", [sa.Column("title", sa.String(180), nullable=False), sa.Column("description", sa.Text()), sa.Column("severity", sa.String(16), nullable=False), sa.Column("status", sa.String(24), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False)]),
        ("pm_issues", [sa.Column("title", sa.String(180), nullable=False), sa.Column("description", sa.Text()), sa.Column("priority", sa.String(16), nullable=False), sa.Column("status", sa.String(24), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False)]),
    ]:
        op.create_table(table,
            sa.Column("id", sa.UUID(), nullable=False), sa.Column("project_id", sa.UUID(), nullable=False),
            *extra,
            sa.ForeignKeyConstraint(["project_id"], ["pm_projects.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"))
        op.create_index(f"ix_{table}_project_id", table, ["project_id"])

    op.create_table("pm_time_entries",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("project_id", sa.UUID(), nullable=False),
        sa.Column("task_id", sa.UUID()), sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("hours", sa.Numeric(8,2), nullable=False), sa.Column("work_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("description", sa.Text()), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["pm_projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["task_id"], ["bos_tasks.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_pm_time_entries_project_id", "pm_time_entries", ["project_id"])

    op.create_table("com_conversations",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("title", sa.String(180)), sa.Column("conversation_type", sa.String(24), nullable=False),
        sa.Column("department_id", sa.UUID()), sa.Column("project_id", sa.UUID()),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["department_id"], ["business_departments.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["project_id"], ["pm_projects.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_com_conversations_business_id", "com_conversations", ["business_id"])

    op.create_table("com_conversation_members",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("conversation_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False), sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["conversation_id"], ["com_conversations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("conversation_id", "user_id", name="uq_com_conversation_member"))
    op.create_index("ix_com_conversation_members_conversation_id", "com_conversation_members", ["conversation_id"])

    op.create_table("com_messages",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("conversation_id", sa.UUID(), nullable=False),
        sa.Column("sender_user_id", sa.UUID(), nullable=False), sa.Column("content", sa.Text(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["conversation_id"], ["com_conversations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["sender_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_com_messages_conversation_id", "com_messages", ["conversation_id"])

    op.create_table("com_meetings",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("title", sa.String(180), nullable=False), sa.Column("start_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_at", sa.DateTime(timezone=True), nullable=False), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_com_meetings_business_id", "com_meetings", ["business_id"])


def downgrade():
    for table in ["com_meetings", "com_messages", "com_conversation_members", "com_conversations",
                  "pm_time_entries", "pm_issues", "pm_risks", "pm_milestones", "pm_project_members", "pm_projects",
                  "hr_job_applications", "hr_leave_requests", "hr_vacancies", "hr_employees",
                  "crm_interactions", "crm_opportunities", "crm_customers", "crm_leads"]:
        op.drop_table(table)
