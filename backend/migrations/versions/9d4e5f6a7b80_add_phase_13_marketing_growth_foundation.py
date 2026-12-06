"""add phase 13 marketing growth foundation

Revision ID: 9d4e5f6a7b80
Revises: 8c2d4e1f7a90
"""
from alembic import op
import sqlalchemy as sa

revision = "9d4e5f6a7b80"
down_revision = "8c2d4e1f7a90"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("marketing_strategies",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("title", sa.String(180), nullable=False), sa.Column("objective", sa.Text()),
        sa.Column("target_audience", sa.Text()), sa.Column("positioning", sa.Text()),
        sa.Column("budget", sa.Numeric(18,4), nullable=False), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_marketing_strategies_business_id", "marketing_strategies", ["business_id"])

    op.create_table("marketing_market_research",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("title", sa.String(180), nullable=False), sa.Column("market_segment", sa.String(180)),
        sa.Column("findings", sa.Text()), sa.Column("source", sa.String(180)),
        sa.Column("status", sa.String(24), nullable=False), sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_marketing_market_research_business_id", "marketing_market_research", ["business_id"])

    op.create_table("marketing_competitors",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(180), nullable=False), sa.Column("website", sa.String(255)),
        sa.Column("strengths", sa.Text()), sa.Column("weaknesses", sa.Text()),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("business_id", "name", name="uq_marketing_competitor"))
    op.create_index("ix_marketing_competitors_business_id", "marketing_competitors", ["business_id"])

    op.create_table("marketing_campaigns",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("campaign_number", sa.String(64), nullable=False), sa.Column("name", sa.String(180), nullable=False),
        sa.Column("campaign_type", sa.String(32), nullable=False), sa.Column("objective", sa.Text()),
        sa.Column("channel", sa.String(32), nullable=False), sa.Column("budget", sa.Numeric(18,4), nullable=False),
        sa.Column("start_at", sa.DateTime(timezone=True)), sa.Column("end_at", sa.DateTime(timezone=True)),
        sa.Column("status", sa.String(24), nullable=False), sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("business_id", "campaign_number", name="uq_marketing_campaign_number"))
    op.create_index("ix_marketing_campaigns_business_id", "marketing_campaigns", ["business_id"])

    op.create_table("marketing_content_drafts",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("campaign_id", sa.UUID()), sa.Column("title", sa.String(180), nullable=False),
        sa.Column("content_type", sa.String(32), nullable=False), sa.Column("channel", sa.String(32), nullable=False),
        sa.Column("body", sa.Text(), nullable=False), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("ai_generated", sa.Boolean(), nullable=False), sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["campaign_id"], ["marketing_campaigns.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_marketing_content_drafts_business_id", "marketing_content_drafts", ["business_id"])

    op.create_table("marketing_websites",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(180), nullable=False), sa.Column("slug", sa.String(180), nullable=False),
        sa.Column("domain", sa.String(255)), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("business_id", "slug", name="uq_marketing_website_slug"))
    op.create_index("ix_marketing_websites_business_id", "marketing_websites", ["business_id"])

    op.create_table("marketing_landing_pages",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("campaign_id", sa.UUID()), sa.Column("title", sa.String(180), nullable=False),
        sa.Column("slug", sa.String(180), nullable=False), sa.Column("headline", sa.String(255)),
        sa.Column("body", sa.Text()), sa.Column("call_to_action", sa.String(64), nullable=False),
        sa.Column("status", sa.String(24), nullable=False), sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["campaign_id"], ["marketing_campaigns.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("business_id", "slug", name="uq_marketing_landing_slug"))
    op.create_index("ix_marketing_landing_pages_business_id", "marketing_landing_pages", ["business_id"])

    op.create_table("marketing_landing_submissions",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("landing_page_id", sa.UUID(), nullable=False),
        sa.Column("business_id", sa.UUID(), nullable=False), sa.Column("name", sa.String(180), nullable=False),
        sa.Column("email", sa.String(320)), sa.Column("phone", sa.String(32)), sa.Column("message", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["landing_page_id"], ["marketing_landing_pages.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_marketing_landing_submissions_landing_page_id", "marketing_landing_submissions", ["landing_page_id"])
    op.create_index("ix_marketing_landing_submissions_business_id", "marketing_landing_submissions", ["business_id"])


def downgrade():
    for table in ["marketing_landing_submissions", "marketing_landing_pages", "marketing_websites",
                  "marketing_content_drafts", "marketing_campaigns", "marketing_competitors",
                  "marketing_market_research", "marketing_strategies"]:
        op.drop_table(table)
