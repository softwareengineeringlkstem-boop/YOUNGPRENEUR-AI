"""add role_code to organization and business memberships

Revision ID: a7c3e9f1b2d4
Revises: d1e2f3a4b5c6
"""
from alembic import op
import sqlalchemy as sa

revision = "a7c3e9f1b2d4"
down_revision = "d1e2f3a4b5c6"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("organization_memberships", schema=None) as batch_op:
        batch_op.add_column(sa.Column("role_code", sa.String(length=64), server_default="organization_member", nullable=False))
    with op.batch_alter_table("business_memberships", schema=None) as batch_op:
        batch_op.add_column(sa.Column("role_code", sa.String(length=64), server_default="business_employee", nullable=False))
    # Everyone who already exists keeps working: whoever created an organization or
    # business becomes its owner; other existing members stay at the lowest regular role.
    op.execute(
        "UPDATE organization_memberships SET role_code = 'organization_owner' "
        "WHERE EXISTS (SELECT 1 FROM organizations o WHERE o.id = organization_memberships.organization_id "
        "AND o.created_by_user_id = organization_memberships.user_id)")
    op.execute(
        "UPDATE business_memberships SET role_code = 'business_owner' "
        "WHERE EXISTS (SELECT 1 FROM businesses b WHERE b.id = business_memberships.business_id "
        "AND b.created_by_user_id = business_memberships.user_id)")


def downgrade():
    with op.batch_alter_table("business_memberships", schema=None) as batch_op:
        batch_op.drop_column("role_code")
    with op.batch_alter_table("organization_memberships", schema=None) as batch_op:
        batch_op.drop_column("role_code")