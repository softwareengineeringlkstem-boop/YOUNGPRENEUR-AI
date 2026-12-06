"""add phase 18 monetization and integrations foundation

Revision ID: b5e7d2a9c4f1
Revises: a4f2c8d1e7b3
"""
from alembic import op
import sqlalchemy as sa

revision = "b5e7d2a9c4f1"
down_revision = "a4f2c8d1e7b3"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("subscription_plans",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("code", sa.String(64), nullable=False),
        sa.Column("name", sa.String(180), nullable=False), sa.Column("description", sa.Text()),
        sa.Column("target_segment", sa.String(64), nullable=False), sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("billing_interval", sa.String(24), nullable=False), sa.Column("price", sa.Numeric(18,4), nullable=False),
        sa.Column("trial_days", sa.Integer(), nullable=False), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("public_visible", sa.Boolean(), nullable=False), sa.Column("limits", sa.JSON(), nullable=False),
        sa.Column("entitlements", sa.JSON(), nullable=False), sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("effective_at", sa.DateTime(timezone=True)), sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("code", "version", name="uq_subscription_plan_code_version"))

    op.create_table("customer_subscriptions",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False), sa.Column("plan_id", sa.UUID(), nullable=False),
        sa.Column("status", sa.String(24), nullable=False), sa.Column("activation_source", sa.String(32), nullable=False),
        sa.Column("trial_end_at", sa.DateTime(timezone=True)), sa.Column("current_period_start", sa.DateTime(timezone=True)),
        sa.Column("current_period_end", sa.DateTime(timezone=True)), sa.Column("cancelled_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plan_id"], ["subscription_plans.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_customer_subscriptions_business_id", "customer_subscriptions", ["business_id"])
    op.create_index("ix_customer_subscriptions_business_status", "customer_subscriptions", ["business_id", "status"])

    op.create_table("entitlement_grants",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("feature_code", sa.String(64), nullable=False), sa.Column("source", sa.String(32), nullable=False),
        sa.Column("subscription_id", sa.UUID()), sa.Column("limit_value", sa.Integer()),
        sa.Column("usage_count", sa.Integer(), nullable=False), sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True)), sa.Column("granted_by_user_id", sa.UUID()),
        sa.Column("status", sa.String(24), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["subscription_id"], ["customer_subscriptions.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["granted_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_entitlement_grants_business_id", "entitlement_grants", ["business_id"])
    op.create_index("ix_entitlement_grants_business_feature", "entitlement_grants", ["business_id", "feature_code"])

    op.create_table("payment_transactions",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False), sa.Column("subscription_id", sa.UUID()),
        sa.Column("plan_id", sa.UUID(), nullable=False), sa.Column("provider", sa.String(32), nullable=False),
        sa.Column("provider_reference", sa.String(255)), sa.Column("idempotency_key", sa.String(128), nullable=False),
        sa.Column("amount", sa.Numeric(18,4), nullable=False), sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("status", sa.String(24), nullable=False), sa.Column("verified_at", sa.DateTime(timezone=True)),
        sa.Column("failure_reason", sa.Text()), sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["subscription_id"], ["customer_subscriptions.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["plan_id"], ["subscription_plans.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("business_id", "idempotency_key", name="uq_payment_idempotency"),
        sa.UniqueConstraint("provider", "provider_reference", name="uq_payment_provider_reference"))
    op.create_index("ix_payment_transactions_business_id", "payment_transactions", ["business_id"])
    op.create_index("ix_payment_transactions_status", "payment_transactions", ["business_id", "status"])

    op.create_table("platform_invoices",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("subscription_id", sa.UUID()), sa.Column("reference", sa.String(64), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False), sa.Column("amount", sa.Numeric(18,4), nullable=False),
        sa.Column("tax_amount", sa.Numeric(18,4), nullable=False), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("issued_at", sa.DateTime(timezone=True)), sa.Column("due_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["subscription_id"], ["customer_subscriptions.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("business_id", "reference", name="uq_platform_invoice_reference"))
    op.create_index("ix_platform_invoices_business_id", "platform_invoices", ["business_id"])

    op.create_table("ai_credit_accounts",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False), sa.Column("balance", sa.Numeric(18,4), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("business_id", "user_id", name="uq_ai_credit_account"))
    op.create_index("ix_ai_credit_accounts_business_id", "ai_credit_accounts", ["business_id"])

    op.create_table("ai_credit_ledger",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("account_id", sa.UUID(), nullable=False),
        sa.Column("business_id", sa.UUID(), nullable=False), sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("direction", sa.String(8), nullable=False), sa.Column("amount", sa.Numeric(18,4), nullable=False),
        sa.Column("reason", sa.String(180), nullable=False), sa.Column("source", sa.String(32), nullable=False),
        sa.Column("idempotency_key", sa.String(128), nullable=False), sa.Column("related_usage_id", sa.UUID()),
        sa.Column("expires_at", sa.DateTime(timezone=True)), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["account_id"], ["ai_credit_accounts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["related_usage_id"], ["ai_usage_records.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("idempotency_key", name="uq_ai_credit_idempotency"))
    op.create_index("ix_ai_credit_ledger_account_id", "ai_credit_ledger", ["account_id"])

    op.create_table("integration_connections",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("provider", sa.String(64), nullable=False), sa.Column("display_name", sa.String(180), nullable=False),
        sa.Column("status", sa.String(24), nullable=False), sa.Column("credential_fingerprint", sa.String(64)),
        sa.Column("scopes", sa.JSON(), nullable=False), sa.Column("last_tested_at", sa.DateTime(timezone=True)),
        sa.Column("last_error", sa.Text()), sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("business_id", "provider", name="uq_integration_business_provider"))
    op.create_index("ix_integration_connections_business_id", "integration_connections", ["business_id"])

    op.create_table("monetization_webhooks",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(180), nullable=False), sa.Column("url", sa.String(2048), nullable=False),
        sa.Column("secret_fingerprint", sa.String(64), nullable=False), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("business_id", "name", name="uq_monetization_webhook_name"))
    op.create_index("ix_monetization_webhooks_business_id", "monetization_webhooks", ["business_id"])


def downgrade():
    for table in ["monetization_webhooks", "integration_connections", "ai_credit_ledger", "ai_credit_accounts",
                  "platform_invoices", "payment_transactions", "entitlement_grants",
                  "customer_subscriptions", "subscription_plans"]:
        op.drop_table(table)
