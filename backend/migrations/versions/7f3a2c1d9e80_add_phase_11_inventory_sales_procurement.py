"""add phase 11 inventory sales procurement

Revision ID: 7f3a2c1d9e80
Revises: 4b61c2ef9017
"""
from alembic import op
import sqlalchemy as sa

revision = "7f3a2c1d9e80"
down_revision = "4b61c2ef9017"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("inv_categories",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(180), nullable=False), sa.Column("description", sa.Text()),
        sa.Column("status", sa.String(16), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("business_id", "name", name="uq_inv_category"))
    op.create_index("ix_inv_categories_business_id", "inv_categories", ["business_id"])

    op.create_table("inv_units",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("code", sa.String(16), nullable=False), sa.Column("name", sa.String(64), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("business_id", "code", name="uq_inv_unit"))
    op.create_index("ix_inv_units_business_id", "inv_units", ["business_id"])

    op.create_table("inv_warehouses",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("code", sa.String(32), nullable=False), sa.Column("name", sa.String(180), nullable=False),
        sa.Column("address", sa.Text()), sa.Column("warehouse_type", sa.String(24), nullable=False),
        sa.Column("status", sa.String(16), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("business_id", "code", name="uq_inv_warehouse"))
    op.create_index("ix_inv_warehouses_business_id", "inv_warehouses", ["business_id"])

    op.create_table("inv_warehouse_locations",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("warehouse_id", sa.UUID(), nullable=False),
        sa.Column("code", sa.String(32), nullable=False), sa.Column("name", sa.String(180), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.ForeignKeyConstraint(["warehouse_id"], ["inv_warehouses.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("warehouse_id", "code", name="uq_inv_location"))
    op.create_index("ix_inv_warehouse_locations_warehouse_id", "inv_warehouse_locations", ["warehouse_id"])

    op.create_table("inv_products",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("category_id", sa.UUID()), sa.Column("unit_id", sa.UUID()),
        sa.Column("sku", sa.String(64), nullable=False), sa.Column("name", sa.String(180), nullable=False),
        sa.Column("product_type", sa.String(16), nullable=False), sa.Column("barcode", sa.String(64)),
        sa.Column("description", sa.Text()), sa.Column("sale_price", sa.Numeric(18,4), nullable=False),
        sa.Column("purchase_cost", sa.Numeric(18,4), nullable=False), sa.Column("reorder_level", sa.Numeric(18,4), nullable=False),
        sa.Column("track_inventory", sa.Boolean(), nullable=False), sa.Column("track_batches", sa.Boolean(), nullable=False),
        sa.Column("track_serials", sa.Boolean(), nullable=False), sa.Column("status", sa.String(16), nullable=False),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["category_id"], ["inv_categories.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["unit_id"], ["inv_units.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("business_id", "sku", name="uq_inv_product_sku"))
    op.create_index("ix_inv_products_business_id", "inv_products", ["business_id"])
    op.create_index("ix_inv_products_category_id", "inv_products", ["category_id"])

    op.create_table("inv_stock_balances",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("warehouse_id", sa.UUID(), nullable=False), sa.Column("location_id", sa.UUID()),
        sa.Column("product_id", sa.UUID(), nullable=False), sa.Column("quantity", sa.Numeric(18,4), nullable=False),
        sa.Column("reserved_quantity", sa.Numeric(18,4), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["warehouse_id"], ["inv_warehouses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["location_id"], ["inv_warehouse_locations.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["product_id"], ["inv_products.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("business_id", "warehouse_id", "product_id", name="uq_inv_stock_balance"))
    op.create_index("ix_inv_stock_balances_business_id", "inv_stock_balances", ["business_id"])
    op.create_index("ix_inv_stock_balances_warehouse_id", "inv_stock_balances", ["warehouse_id"])
    op.create_index("ix_inv_stock_balances_product_id", "inv_stock_balances", ["product_id"])

    op.create_table("inv_stock_movements",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("warehouse_id", sa.UUID(), nullable=False), sa.Column("product_id", sa.UUID(), nullable=False),
        sa.Column("movement_type", sa.String(32), nullable=False), sa.Column("quantity_delta", sa.Numeric(18,4), nullable=False),
        sa.Column("reference_type", sa.String(32)), sa.Column("reference_id", sa.UUID()), sa.Column("description", sa.String(255)),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["warehouse_id"], ["inv_warehouses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["product_id"], ["inv_products.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_inv_stock_movements_business_id", "inv_stock_movements", ["business_id"])
    op.create_index("ix_inv_stock_movements_warehouse_id", "inv_stock_movements", ["warehouse_id"])
    op.create_index("ix_inv_stock_movements_product_id", "inv_stock_movements", ["product_id"])

    op.create_table("inv_stock_adjustments",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("warehouse_id", sa.UUID(), nullable=False), sa.Column("product_id", sa.UUID(), nullable=False),
        sa.Column("quantity_delta", sa.Numeric(18,4), nullable=False), sa.Column("reason", sa.String(64), nullable=False),
        sa.Column("status", sa.String(16), nullable=False), sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("approved_by_user_id", sa.UUID()), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["warehouse_id"], ["inv_warehouses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["product_id"], ["inv_products.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["approved_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_inv_stock_adjustments_business_id", "inv_stock_adjustments", ["business_id"])

    op.create_table("inv_stock_transfers",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("source_warehouse_id", sa.UUID(), nullable=False), sa.Column("destination_warehouse_id", sa.UUID(), nullable=False),
        sa.Column("product_id", sa.UUID(), nullable=False), sa.Column("quantity", sa.Numeric(18,4), nullable=False),
        sa.Column("status", sa.String(16), nullable=False), sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["source_warehouse_id"], ["inv_warehouses.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["destination_warehouse_id"], ["inv_warehouses.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["product_id"], ["inv_products.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_inv_stock_transfers_business_id", "inv_stock_transfers", ["business_id"])

    _create_procurement_and_sales(op)


def _create_procurement_and_sales(op):
    op.create_table("procurement_requests",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("requested_by_user_id", sa.UUID(), nullable=False), sa.Column("title", sa.String(180), nullable=False),
        sa.Column("description", sa.Text()), sa.Column("status", sa.String(16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["requested_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_procurement_requests_business_id", "procurement_requests", ["business_id"])

    op.create_table("procurement_purchase_orders",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("warehouse_id", sa.UUID(), nullable=False), sa.Column("supplier_name", sa.String(180), nullable=False),
        sa.Column("order_number", sa.String(64), nullable=False), sa.Column("status", sa.String(16), nullable=False),
        sa.Column("total_amount", sa.Numeric(18,4), nullable=False), sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["warehouse_id"], ["inv_warehouses.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("business_id", "order_number", name="uq_proc_po_number"))
    op.create_index("ix_procurement_purchase_orders_business_id", "procurement_purchase_orders", ["business_id"])

    op.create_table("procurement_purchase_order_lines",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("purchase_order_id", sa.UUID(), nullable=False),
        sa.Column("product_id", sa.UUID(), nullable=False), sa.Column("quantity", sa.Numeric(18,4), nullable=False),
        sa.Column("received_quantity", sa.Numeric(18,4), nullable=False), sa.Column("unit_cost", sa.Numeric(18,4), nullable=False),
        sa.ForeignKeyConstraint(["purchase_order_id"], ["procurement_purchase_orders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["product_id"], ["inv_products.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_procurement_purchase_order_lines_purchase_order_id", "procurement_purchase_order_lines", ["purchase_order_id"])

    op.create_table("procurement_goods_receipts",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("purchase_order_id", sa.UUID(), nullable=False), sa.Column("warehouse_id", sa.UUID(), nullable=False),
        sa.Column("receipt_number", sa.String(64), nullable=False), sa.Column("status", sa.String(16), nullable=False),
        sa.Column("created_by_user_id", sa.UUID(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["purchase_order_id"], ["procurement_purchase_orders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["warehouse_id"], ["inv_warehouses.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("business_id", "receipt_number", name="uq_inv_goods_receipt"))
    op.create_index("ix_procurement_goods_receipts_business_id", "procurement_goods_receipts", ["business_id"])
    op.create_index("ix_procurement_goods_receipts_purchase_order_id", "procurement_goods_receipts", ["purchase_order_id"])

    op.create_table("procurement_goods_receipt_lines",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("receipt_id", sa.UUID(), nullable=False),
        sa.Column("purchase_order_line_id", sa.UUID(), nullable=False), sa.Column("quantity", sa.Numeric(18,4), nullable=False),
        sa.ForeignKeyConstraint(["receipt_id"], ["procurement_goods_receipts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["purchase_order_line_id"], ["procurement_purchase_order_lines.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_procurement_goods_receipt_lines_receipt_id", "procurement_goods_receipt_lines", ["receipt_id"])

    op.create_table("sales_orders",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("warehouse_id", sa.UUID(), nullable=False), sa.Column("customer_name", sa.String(180), nullable=False),
        sa.Column("order_number", sa.String(64), nullable=False), sa.Column("status", sa.String(16), nullable=False),
        sa.Column("total_amount", sa.Numeric(18,4), nullable=False), sa.Column("created_by_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["warehouse_id"], ["inv_warehouses.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("business_id", "order_number", name="uq_sales_order_number"))
    op.create_index("ix_sales_orders_business_id", "sales_orders", ["business_id"])

    op.create_table("sales_order_lines",
        sa.Column("id", sa.UUID(), nullable=False), sa.Column("sales_order_id", sa.UUID(), nullable=False),
        sa.Column("product_id", sa.UUID(), nullable=False), sa.Column("quantity", sa.Numeric(18,4), nullable=False),
        sa.Column("unit_price", sa.Numeric(18,4), nullable=False),
        sa.ForeignKeyConstraint(["sales_order_id"], ["sales_orders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["product_id"], ["inv_products.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_sales_order_lines_sales_order_id", "sales_order_lines", ["sales_order_id"])


def downgrade():
    for table in ["sales_order_lines", "sales_orders", "procurement_goods_receipt_lines",
                  "procurement_goods_receipts", "procurement_purchase_order_lines",
                  "procurement_purchase_orders", "procurement_requests", "inv_stock_transfers",
                  "inv_stock_adjustments", "inv_stock_movements", "inv_stock_balances",
                  "inv_warehouse_locations", "inv_warehouses", "inv_products", "inv_units", "inv_categories"]:
        op.drop_table(table)
