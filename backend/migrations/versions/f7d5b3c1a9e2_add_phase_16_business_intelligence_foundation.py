"""add phase 16 business intelligence foundation

Revision ID: f7d5b3c1a9e2
Revises: e6a2c9d4f7b1
"""
from alembic import op
import sqlalchemy as sa

revision = "f7d5b3c1a9e2"
down_revision = "e6a2c9d4f7b1"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("bi_data_sources",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("code", sa.String(64), nullable=False), sa.Column("name", sa.String(180), nullable=False),
        sa.Column("source_table", sa.String(128), nullable=False), sa.Column("data_category", sa.String(64), nullable=False),
        sa.Column("freshness_at", sa.DateTime(timezone=True)), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("business_id", "code", name="uq_bi_data_source"))
    op.create_index("ix_bi_data_sources_business_id", "bi_data_sources", ["business_id"])

    op.create_table("bi_metric_definitions",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("code", sa.String(64), nullable=False), sa.Column("name", sa.String(180), nullable=False),
        sa.Column("description", sa.Text()), sa.Column("formula", sa.JSON(), nullable=False),
        sa.Column("source_tables", sa.JSON(), nullable=False), sa.Column("unit", sa.String(32), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("business_id", "code", name="uq_bi_metric_definition"))
    op.create_index("ix_bi_metric_definitions_business_id", "bi_metric_definitions", ["business_id"])

    op.create_table("bi_reports",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("reference", sa.String(64), nullable=False), sa.Column("title", sa.String(180), nullable=False),
        sa.Column("category", sa.String(48), nullable=False), sa.Column("period_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("period_end", sa.DateTime(timezone=True), nullable=False), sa.Column("filters", sa.JSON(), nullable=False),
        sa.Column("data_sources", sa.JSON(), nullable=False), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True)), sa.Column("generated_by_user_id", sa.UUID()),
        sa.Column("current_version", sa.Integer(), nullable=False), sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["generated_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("business_id", "reference", name="uq_bi_report_reference"))
    op.create_index("ix_bi_reports_business_id", "bi_reports", ["business_id"])

    op.create_table("bi_report_versions",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("report_id", sa.UUID(), nullable=False),
        sa.Column("business_id", sa.UUID(), nullable=False), sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("period_start", sa.DateTime(timezone=True), nullable=False), sa.Column("period_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("filters", sa.JSON(), nullable=False), sa.Column("data_sources", sa.JSON(), nullable=False),
        sa.Column("calculations", sa.JSON(), nullable=False), sa.Column("data_freshness_at", sa.DateTime(timezone=True)),
        sa.Column("status", sa.String(24), nullable=False), sa.Column("generated_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["report_id"], ["bi_reports.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["generated_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_bi_report_versions_report_id", "bi_report_versions", ["report_id"])
    op.create_index("ix_bi_report_versions_business_id", "bi_report_versions", ["business_id"])

    op.create_table("bi_insights",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("reference", sa.String(64), nullable=False), sa.Column("category", sa.String(48), nullable=False),
        sa.Column("title", sa.String(180), nullable=False), sa.Column("description", sa.Text(), nullable=False),
        sa.Column("metric_code", sa.String(64)), sa.Column("current_value", sa.Numeric(18,4)),
        sa.Column("comparison_value", sa.Numeric(18,4)), sa.Column("evidence", sa.JSON(), nullable=False),
        sa.Column("confidence", sa.String(24), nullable=False), sa.Column("severity", sa.String(16), nullable=False),
        sa.Column("status", sa.String(24), nullable=False), sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("business_id", "reference", name="uq_bi_insight_reference"))
    op.create_index("ix_bi_insights_business_id", "bi_insights", ["business_id"])
    op.create_index("ix_bi_insights_status", "bi_insights", ["business_id", "status"])

    op.create_table("bi_anomalies",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("reference", sa.String(64), nullable=False), sa.Column("category", sa.String(48), nullable=False),
        sa.Column("metric_code", sa.String(64), nullable=False), sa.Column("observed_value", sa.Numeric(18,4), nullable=False),
        sa.Column("expected_low", sa.Numeric(18,4), nullable=False), sa.Column("expected_high", sa.Numeric(18,4), nullable=False),
        sa.Column("detection_method", sa.String(64), nullable=False), sa.Column("severity", sa.String(16), nullable=False),
        sa.Column("source_records", sa.JSON(), nullable=False), sa.Column("status", sa.String(24), nullable=False),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_bi_anomalies_business_id", "bi_anomalies", ["business_id"])

    op.create_table("bi_forecasts",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("reference", sa.String(64), nullable=False), sa.Column("metric_code", sa.String(64), nullable=False),
        sa.Column("horizon", sa.String(24), nullable=False), sa.Column("forecast_value", sa.Numeric(18,4), nullable=False),
        sa.Column("lower_estimate", sa.Numeric(18,4), nullable=False), sa.Column("upper_estimate", sa.Numeric(18,4), nullable=False),
        sa.Column("method", sa.String(64), nullable=False), sa.Column("model_version", sa.String(32), nullable=False),
        sa.Column("training_period", sa.JSON(), nullable=False), sa.Column("assumptions", sa.JSON(), nullable=False),
        sa.Column("limitations", sa.JSON(), nullable=False), sa.Column("source_references", sa.JSON(), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False), sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_bi_forecasts_business_id", "bi_forecasts", ["business_id"])

    op.create_table("bi_business_health_snapshots",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("period_start", sa.DateTime(timezone=True), nullable=False), sa.Column("period_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("overall_status", sa.String(24), nullable=False), sa.Column("overall_score", sa.Numeric(5,2)),
        sa.Column("indicators", sa.JSON(), nullable=False), sa.Column("formula", sa.JSON(), nullable=False),
        sa.Column("missing_data", sa.JSON(), nullable=False), sa.Column("calculated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_bi_health_business_id", "bi_business_health_snapshots", ["business_id"])


def downgrade():
    for table in ["bi_business_health_snapshots", "bi_forecasts", "bi_anomalies", "bi_insights",
                  "bi_report_versions", "bi_reports", "bi_metric_definitions", "bi_data_sources"]:
        op.drop_table(table)
