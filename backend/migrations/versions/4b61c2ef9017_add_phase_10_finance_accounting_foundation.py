"""add phase 10 finance and accounting foundation

Revision ID: 4b61c2ef9017
Revises: 6c1d9a5e8b42
"""

from alembic import op
import sqlalchemy as sa


revision = "4b61c2ef9017"
down_revision = "6c1d9a5e8b42"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("finance_settings",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("base_currency", sa.String(3), nullable=False),
        sa.Column("accounting_method", sa.String(16), nullable=False),
        sa.Column("fiscal_year_start_month", sa.Integer(), nullable=False),
        sa.Column("tax_registration_number", sa.String(64), nullable=True),
        sa.Column("tax_country", sa.String(2), nullable=False),
        sa.Column("vat_registered", sa.Boolean(), nullable=False),
        sa.Column("invoice_prefix", sa.String(16), nullable=False),
        sa.Column("updated_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["updated_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("business_id"),
    )
    op.create_index("ix_finance_settings_business_id", "finance_settings", ["business_id"], unique=True)

    op.create_table("finance_periods",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(32), nullable=False),
        sa.Column("start_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("closed_by_user_id", sa.UUID(), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["closed_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("business_id", "name", name="uq_finance_period"),
    )
    op.create_index("ix_finance_periods_business_id", "finance_periods", ["business_id"])

    op.create_table("finance_accounts",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("code", sa.String(32), nullable=False),
        sa.Column("name", sa.String(180), nullable=False),
        sa.Column("account_type", sa.String(16), nullable=False),
        sa.Column("normal_balance", sa.String(6), nullable=False),
        sa.Column("parent_account_id", sa.UUID(), nullable=True),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["parent_account_id"], ["finance_accounts.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("business_id", "code", name="uq_finance_account_code"),
    )
    op.create_index("ix_finance_accounts_business_id", "finance_accounts", ["business_id"])

    op.create_table("finance_journals",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("period_id", sa.UUID(), nullable=True),
        sa.Column("reference", sa.String(64), nullable=True),
        sa.Column("description", sa.String(255), nullable=False),
        sa.Column("entry_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source_type", sa.String(32), nullable=False),
        sa.Column("source_id", sa.UUID(), nullable=True),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("reversal_of_id", sa.UUID(), nullable=True),
        sa.Column("posted_by_user_id", sa.UUID(), nullable=True),
        sa.Column("posted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["period_id"], ["finance_periods.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["reversal_of_id"], ["finance_journals.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["posted_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_finance_journals_business_id", "finance_journals", ["business_id"])
    op.create_index("ix_finance_journals_period_id", "finance_journals", ["period_id"])

    op.create_table("finance_journal_lines",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("journal_id", sa.UUID(), nullable=False),
        sa.Column("account_id", sa.UUID(), nullable=False),
        sa.Column("debit", sa.Numeric(18, 4), nullable=False),
        sa.Column("credit", sa.Numeric(18, 4), nullable=False),
        sa.Column("description", sa.String(255), nullable=True),
        sa.ForeignKeyConstraint(["journal_id"], ["finance_journals.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["account_id"], ["finance_accounts.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_finance_journal_lines_journal_id", "finance_journal_lines", ["journal_id"])
    op.create_index("ix_finance_journal_lines_account_id", "finance_journal_lines", ["account_id"])

    op.create_table("finance_transactions",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("journal_id", sa.UUID(), nullable=True),
        sa.Column("transaction_type", sa.String(16), nullable=False),
        sa.Column("transaction_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("amount", sa.Numeric(18, 4), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("reference", sa.String(64), nullable=True),
        sa.Column("description", sa.String(255), nullable=False),
        sa.Column("counterparty", sa.String(180), nullable=True),
        sa.Column("category_account_id", sa.UUID(), nullable=True),
        sa.Column("payment_account_id", sa.UUID(), nullable=True),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["journal_id"], ["finance_journals.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["category_account_id"], ["finance_accounts.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["payment_account_id"], ["finance_accounts.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_finance_transactions_business_id", "finance_transactions", ["business_id"])


def downgrade():
    op.drop_table("finance_transactions")
    op.drop_table("finance_journal_lines")
    op.drop_table("finance_journals")
    op.drop_table("finance_accounts")
    op.drop_table("finance_periods")
    op.drop_table("finance_settings")
