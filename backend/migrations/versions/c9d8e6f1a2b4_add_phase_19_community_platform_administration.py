"""add phase 19 community and platform administration foundation

Revision ID: c9d8e6f1a2b4
Revises: b5e7d2a9c4f1
"""
from alembic import op
import sqlalchemy as sa

revision = "c9d8e6f1a2b4"
down_revision = "b5e7d2a9c4f1"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("community_profiles",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("username", sa.String(64)), sa.Column("display_name", sa.String(120), nullable=False),
        sa.Column("bio", sa.Text()), sa.Column("country_code", sa.String(2)), sa.Column("city", sa.String(120)),
        sa.Column("interests", sa.JSON(), nullable=False), sa.Column("skills", sa.JSON(), nullable=False),
        sa.Column("needs_help_with", sa.JSON(), nullable=False), sa.Column("can_help_with", sa.JSON(), nullable=False),
        sa.Column("visibility", sa.String(24), nullable=False), sa.Column("mentorship_available", sa.Boolean(), nullable=False),
        sa.Column("status", sa.String(24), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("user_id"), sa.UniqueConstraint("username"))
    op.create_index("ix_community_profiles_user_id", "community_profiles", ["user_id"])

    op.create_table("community_connections",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("requester_id", sa.UUID(), nullable=False),
        sa.Column("recipient_id", sa.UUID(), nullable=False), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("resolved_at", sa.DateTime(timezone=True)),
        sa.ForeignKeyConstraint(["requester_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["recipient_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("requester_id", "recipient_id", name="uq_community_connection_request"))
    op.create_index("ix_community_connections_recipient_status", "community_connections", ["recipient_id", "status"])

    op.create_table("community_follows",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("follower_id", sa.UUID(), nullable=False),
        sa.Column("following_id", sa.UUID(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["follower_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["following_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("follower_id", "following_id", name="uq_community_follow"))

    op.create_table("community_blocks",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("blocker_id", sa.UUID(), nullable=False),
        sa.Column("blocked_id", sa.UUID(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["blocker_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["blocked_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("blocker_id", "blocked_id", name="uq_community_block"))

    op.create_table("community_groups",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("owner_user_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(180), nullable=False), sa.Column("description", sa.Text()),
        sa.Column("category", sa.String(64)), sa.Column("visibility", sa.String(24), nullable=False),
        sa.Column("status", sa.String(24), nullable=False), sa.Column("rules", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"))

    op.create_table("community_group_memberships",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("group_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False), sa.Column("role", sa.String(24), nullable=False),
        sa.Column("status", sa.String(24), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["group_id"], ["community_groups.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("group_id", "user_id", name="uq_community_group_member"))

    op.create_table("community_posts",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("author_user_id", sa.UUID(), nullable=False),
        sa.Column("group_id", sa.UUID()), sa.Column("content", sa.Text(), nullable=False),
        sa.Column("visibility", sa.String(24), nullable=False), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("moderation_status", sa.String(24), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["author_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["group_id"], ["community_groups.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_community_posts_author_user_id", "community_posts", ["author_user_id"])
    op.create_index("ix_community_posts_status_created", "community_posts", ["status", "created_at"])

    op.create_table("community_comments",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("post_id", sa.UUID(), nullable=False),
        sa.Column("author_user_id", sa.UUID(), nullable=False), sa.Column("parent_id", sa.UUID()),
        sa.Column("content", sa.Text(), nullable=False), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["post_id"], ["community_posts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["author_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["parent_id"], ["community_comments.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_community_comments_post_id", "community_comments", ["post_id"])

    op.create_table("community_post_reactions",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("post_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False), sa.Column("reaction", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["post_id"], ["community_posts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("post_id", "user_id", "reaction", name="uq_community_post_reaction"))

    op.create_table("community_reports",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("reporter_user_id", sa.UUID(), nullable=False),
        sa.Column("target_type", sa.String(32), nullable=False), sa.Column("target_id", sa.UUID(), nullable=False),
        sa.Column("category", sa.String(48), nullable=False), sa.Column("description", sa.Text(), nullable=False),
        sa.Column("priority", sa.String(16), nullable=False), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("assigned_moderator_id", sa.UUID()), sa.Column("resolution", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("resolved_at", sa.DateTime(timezone=True)),
        sa.ForeignKeyConstraint(["reporter_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["assigned_moderator_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_community_reports_status_priority", "community_reports", ["status", "priority"])

    op.create_table("community_moderation_actions",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("report_id", sa.UUID(), nullable=False),
        sa.Column("moderator_user_id", sa.UUID(), nullable=False), sa.Column("action", sa.String(48), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False), sa.Column("appeal_status", sa.String(24), nullable=False),
        sa.Column("appeal_text", sa.Text()), sa.Column("appeal_decision", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["report_id"], ["community_reports.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["moderator_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))

    op.create_table("support_tickets",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("requester_user_id", sa.UUID(), nullable=False),
        sa.Column("category", sa.String(48), nullable=False), sa.Column("subject", sa.String(180), nullable=False),
        sa.Column("description", sa.Text(), nullable=False), sa.Column("priority", sa.String(16), nullable=False),
        sa.Column("status", sa.String(24), nullable=False), sa.Column("assigned_agent_id", sa.UUID()),
        sa.Column("internal_notes", sa.JSON(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["requester_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["assigned_agent_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_support_tickets_status_priority", "support_tickets", ["status", "priority"])


def downgrade():
    for table in ["support_tickets", "community_moderation_actions", "community_reports",
                  "community_post_reactions", "community_comments", "community_posts",
                  "community_group_memberships", "community_groups", "community_blocks",
                  "community_follows", "community_connections", "community_profiles"]:
        op.drop_table(table)
