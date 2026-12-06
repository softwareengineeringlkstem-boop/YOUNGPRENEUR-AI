"""add phase 14 ai executive foundation

Revision ID: c3f8a1b2d4e6
Revises: 9d4e5f6a7b80
"""
from alembic import op
import sqlalchemy as sa

revision = "c3f8a1b2d4e6"
down_revision = "9d4e5f6a7b80"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "ai_executives",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("role_code", sa.String(48), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("mandate", sa.Text(), nullable=False),
        sa.Column("data_categories", sa.JSON(), nullable=False),
        sa.Column("reports_to_id", sa.UUID()),
        sa.Column("provider_name", sa.String(24), nullable=False),
        sa.Column("model_name", sa.String(120), nullable=False),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["reports_to_id"], ["ai_executives.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("business_id", "role_code", name="uq_ai_executive_business_role"),
        sa.UniqueConstraint("business_id", "id", name="uq_ai_executive_business_id"),
    )
    op.create_index("ix_ai_executives_business_id", "ai_executives", ["business_id"])
    op.create_index("ix_ai_executives_business_status", "ai_executives", ["business_id", "status"])

    op.create_table(
        "ai_executive_conversations",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("executive_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("title", sa.String(180), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["business_id", "executive_id"], ["ai_executives.business_id", "ai_executives.id"], ondelete="CASCADE", name="fk_ai_executive_conversation_executive"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("business_id", "id", name="uq_ai_executive_conversation_business_id"),
    )
    op.create_index("ix_ai_executive_conversations_business_id", "ai_executive_conversations", ["business_id"])
    op.create_index("ix_ai_executive_conversations_business_updated", "ai_executive_conversations", ["business_id", "updated_at"])

    op.create_table(
        "ai_executive_messages",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("conversation_id", sa.UUID(), nullable=False),
        sa.Column("sender_type", sa.String(16), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("provider_name", sa.String(24)),
        sa.Column("model_name", sa.String(120)),
        sa.Column("context_summary", sa.JSON()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["business_id", "conversation_id"], ["ai_executive_conversations.business_id", "ai_executive_conversations.id"], ondelete="CASCADE", name="fk_ai_executive_message_conversation"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ai_executive_messages_business_id", "ai_executive_messages", ["business_id"])
    op.create_index("ix_ai_executive_messages_conversation_created", "ai_executive_messages", ["conversation_id", "created_at"])

    op.create_table(
        "ai_executive_recommendations",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("executive_id", sa.UUID()),
        sa.Column("title", sa.String(180), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("evidence", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("decided_by_user_id", sa.UUID()),
        sa.Column("decision_comments", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True)),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["executive_id"], ["ai_executives.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["decided_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ai_executive_recommendations_business_id", "ai_executive_recommendations", ["business_id"])
    op.create_index("ix_ai_executive_recommendations_business_status", "ai_executive_recommendations", ["business_id", "status"])


def downgrade():
    op.drop_table("ai_executive_recommendations")
    op.drop_table("ai_executive_messages")
    op.drop_table("ai_executive_conversations")
    op.drop_table("ai_executives")
