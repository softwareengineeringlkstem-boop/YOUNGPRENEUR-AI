"""Phase 11 inventory, procurement and sales REST APIs."""

import uuid
from decimal import Decimal, InvalidOperation
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request

from ..extensions import db
from ..bos.policies import get_authorized_business, log_bos_event
from .models import (
    INVCategory, INVUnit, INVProduct, INVWarehouse, INVWarehouseLocation,
    INVStockBalance, INVStockMovement, INVStockAdjustment, INVStockTransfer,
    PROCRequest, PROCPurchaseOrder, PROCPurchaseOrderLine, INVGoodsReceipt,
    INVGoodsReceiptLine, SalesOrder, SalesOrderLine,
)

inventory_blueprint = Blueprint("inventory_sales", __name__)


def valid_uuid(value):
    try:
        return uuid.UUID(str(value))
    except (TypeError, ValueError):
        return None


def body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, (jsonify(error={"code": "VALIDATION_ERROR", "message": "A JSON object is required"}), 400)
    if len(request.get_data(cache=True)) > 65536:
        return None, (jsonify(error={"code": "PAYLOAD_TOO_LARGE", "message": "Request body is too large"}), 413)
    return data, None


def decimal_value(value, field, allow_negative=False):
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None, f"{field} must be numeric"
    if not number.is_finite() or (not allow_negative and number < 0):
        return None, f"{field} must be a {'number' if allow_negative else 'non-negative number'}"
    return number, None


def stock_balance(business_id, warehouse_id, product_id):
    row = db.session.query(INVStockBalance).filter_by(
        business_id=business_id, warehouse_id=warehouse_id, product_id=product_id
    ).first()
    if not row:
        row = INVStockBalance(business_id=business_id, warehouse_id=warehouse_id,
                              product_id=product_id, quantity=Decimal("0"), reserved_quantity=Decimal("0"))
        db.session.add(row)
        db.session.flush()
    return row


def serialize_product(row):
    return {"id": str(row.id), "sku": row.sku, "name": row.name,
            "product_type": row.product_type, "barcode": row.barcode,
            "sale_price": str(row.sale_price), "purchase_cost": str(row.purchase_cost),
            "reorder_level": str(row.reorder_level), "track_inventory": row.track_inventory,
            "track_batches": row.track_batches, "track_serials": row.track_serials,
            "status": row.status}


@inventory_blueprint.route("/inventory-sales/categories", methods=["GET", "POST"])
def categories():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(INVCategory).filter_by(business_id=business.id).order_by(INVCategory.name).all()
        return jsonify(categories=[{"id": str(row.id), "name": row.name, "description": row.description, "status": row.status} for row in rows])
    data, error = body()
    if error:
        return error
    name = str(data.get("name") or "").strip()[:180]
    if not name:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "name is required"}), 400
    if db.session.query(INVCategory).filter_by(business_id=business.id, name=name).first():
        return jsonify(error={"code": "CONFLICT", "message": "Category already exists"}), 409
    row = INVCategory(business_id=business.id, name=name, description=str(data.get("description") or "")[:800] or None)
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "inventory_category_created", "inventory_category", row.id)
    db.session.commit()
    return jsonify(category={"id": str(row.id), "name": row.name, "status": row.status}), 201


@inventory_blueprint.route("/inventory-sales/units", methods=["GET", "POST"])
def units():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(INVUnit).filter_by(business_id=business.id).order_by(INVUnit.code).all()
        return jsonify(units=[{"id": str(row.id), "code": row.code, "name": row.name, "status": row.status} for row in rows])
    data, error = body()
    if error:
        return error
    code = str(data.get("code") or "").strip().upper()[:16]
    name = str(data.get("name") or "").strip()[:64]
    if not code or not name:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "code and name are required"}), 400
    if db.session.query(INVUnit).filter_by(business_id=business.id, code=code).first():
        return jsonify(error={"code": "CONFLICT", "message": "Unit already exists"}), 409
    row = INVUnit(business_id=business.id, code=code, name=name)
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "inventory_unit_created", "inventory_unit", row.id)
    db.session.commit()
    return jsonify(unit={"id": str(row.id), "code": row.code, "name": row.name}), 201


@inventory_blueprint.route("/inventory-sales/products", methods=["GET", "POST"])
def products():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(INVProduct).filter_by(business_id=business.id).order_by(INVProduct.name).all()
        return jsonify(products=[serialize_product(row) for row in rows])
    data, error = body()
    if error:
        return error
    sku = str(data.get("sku") or "").strip().upper()[:64]
    name = str(data.get("name") or "").strip()[:180]
    product_type = str(data.get("product_type") or "goods").lower()
    if not sku or not name or product_type not in {"goods", "service"}:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "sku, name and a valid product_type are required"}), 400
    if db.session.query(INVProduct).filter_by(business_id=business.id, sku=sku).first():
        return jsonify(error={"code": "CONFLICT", "message": "A product with this SKU already exists"}), 409
    sale_price, sale_error = decimal_value(data.get("sale_price", 0), "sale_price")
    purchase_cost, cost_error = decimal_value(data.get("purchase_cost", 0), "purchase_cost")
    reorder_level, reorder_error = decimal_value(data.get("reorder_level", 0), "reorder_level")
    if sale_error or cost_error or reorder_error:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": sale_error or cost_error or reorder_error}), 400
    category_id = valid_uuid(data.get("category_id"))
    unit_id = valid_uuid(data.get("unit_id"))
    if category_id:
        category = db.session.get(INVCategory, category_id)
        if not category or category.business_id != business.id:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "Category is not in this business"}), 400
    if unit_id:
        unit = db.session.get(INVUnit, unit_id)
        if not unit or unit.business_id != business.id:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "Unit is not in this business"}), 400
    row = INVProduct(business_id=business.id, category_id=category_id, unit_id=unit_id,
                     sku=sku, name=name, product_type=product_type,
                     barcode=str(data.get("barcode") or "")[:64] or None,
                     description=str(data.get("description") or "")[:800] or None,
                     sale_price=sale_price, purchase_cost=purchase_cost, reorder_level=reorder_level,
                     track_inventory=data.get("track_inventory", True) is not False,
                     track_batches=data.get("track_batches", False) is True,
                     track_serials=data.get("track_serials", False) is True,
                     created_by_user_id=current.user_id)
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "inventory_product_created", "inventory_product", row.id)
    db.session.commit()
    return jsonify(product=serialize_product(row)), 201


@inventory_blueprint.route("/inventory-sales/warehouses", methods=["GET", "POST"])
def warehouses():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(INVWarehouse).filter_by(business_id=business.id).order_by(INVWarehouse.name).all()
        return jsonify(warehouses=[{"id": str(row.id), "code": row.code, "name": row.name,
                                    "address": row.address, "warehouse_type": row.warehouse_type,
                                    "status": row.status} for row in rows])
    data, error = body()
    if error:
        return error
    code = str(data.get("code") or "").strip().upper()[:32]
    name = str(data.get("name") or "").strip()[:180]
    if not code or not name:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "code and name are required"}), 400
    if db.session.query(INVWarehouse).filter_by(business_id=business.id, code=code).first():
        return jsonify(error={"code": "CONFLICT", "message": "Warehouse code already exists"}), 409
    row = INVWarehouse(business_id=business.id, code=code, name=name,
                       address=str(data.get("address") or "")[:800] or None,
                       warehouse_type=str(data.get("warehouse_type") or "main")[:24])
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "inventory_warehouse_created", "inventory_warehouse", row.id)
    db.session.commit()
    return jsonify(warehouse={"id": str(row.id), "code": row.code, "name": row.name,
                              "warehouse_type": row.warehouse_type, "status": row.status}), 201


@inventory_blueprint.get("/inventory-sales/stock")
def stock():
    business_id = request.args.get("business_id")
    current, business, error = get_authorized_business(business_id)
    if error:
        return error
    rows = db.session.query(INVStockBalance).filter_by(business_id=business.id).all()
    output = []
    for row in rows:
        product = db.session.get(INVProduct, row.product_id)
        warehouse = db.session.get(INVWarehouse, row.warehouse_id)
        output.append({"id": str(row.id), "product_id": str(row.product_id),
                       "product_name": product.name if product else None,
                       "warehouse_id": str(row.warehouse_id),
                       "warehouse_name": warehouse.name if warehouse else None,
                       "quantity": str(row.quantity),
                       "reserved_quantity": str(row.reserved_quantity),
                       "available_quantity": str(Decimal(str(row.quantity)) - Decimal(str(row.reserved_quantity)))})
    return jsonify(stock=output)


@inventory_blueprint.get("/inventory-sales/stock/movements")
def stock_movements():
    business_id = request.args.get("business_id")
    current, business, error = get_authorized_business(business_id)
    if error:
        return error
    rows = db.session.query(INVStockMovement).filter_by(business_id=business.id).order_by(INVStockMovement.created_at.desc()).limit(300).all()
    return jsonify(movements=[{"id": str(row.id), "warehouse_id": str(row.warehouse_id),
                               "product_id": str(row.product_id), "movement_type": row.movement_type,
                               "quantity_delta": str(row.quantity_delta), "reference_type": row.reference_type,
                               "description": row.description, "created_at": row.created_at.isoformat()} for row in rows])


@inventory_blueprint.post("/inventory-sales/stock/adjustments")
def adjust_stock():
    data, error = body()
    if error:
        return error
    current, business, error = get_authorized_business(data.get("business_id"), edit=True)
    if error:
        return error
    warehouse_id = valid_uuid(data.get("warehouse_id"))
    product_id = valid_uuid(data.get("product_id"))
    warehouse = db.session.get(INVWarehouse, warehouse_id) if warehouse_id else None
    product = db.session.get(INVProduct, product_id) if product_id else None
    if not warehouse or warehouse.business_id != business.id or not product or product.business_id != business.id:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Warehouse and product must belong to this business"}), 400
    quantity, quantity_error = decimal_value(data.get("quantity_delta"), "quantity_delta", allow_negative=True)
    reason = str(data.get("reason") or "").strip()[:64]
    if quantity_error or quantity == 0 or not reason:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": quantity_error or "reason is required and quantity_delta cannot be zero"}), 400
    balance = stock_balance(business.id, warehouse.id, product.id)
    new_quantity = Decimal(str(balance.quantity)) + quantity
    if new_quantity < 0:
        return jsonify(error={"code": "INSUFFICIENT_STOCK", "message": "The adjustment would create negative inventory"}), 409
    balance.quantity = new_quantity
    movement = INVStockMovement(business_id=business.id, warehouse_id=warehouse.id,
                                product_id=product.id, movement_type="adjustment",
                                quantity_delta=quantity, reference_type="stock_adjustment",
                                description=reason, created_by_user_id=current.user_id)
    db.session.add(movement)
    db.session.flush()
    adjustment = INVStockAdjustment(business_id=business.id, warehouse_id=warehouse.id,
                                    product_id=product.id, quantity_delta=quantity,
                                    reason=reason, status="approved",
                                    created_by_user_id=current.user_id,
                                    approved_by_user_id=current.user_id)
    db.session.add(adjustment)
    log_bos_event(business.id, current.user_id, "inventory_stock_adjusted", "inventory_stock_adjustment",
                  movement.id, metadata={"quantity_delta": str(quantity), "reason": reason})
    db.session.commit()
    return jsonify(adjustment={"id": str(adjustment.id), "status": adjustment.status,
                               "quantity_delta": str(adjustment.quantity_delta)}), 201


@inventory_blueprint.post("/inventory-sales/stock-transfers")
def create_stock_transfer():
    data, error = body()
    if error:
        return error
    current, business, error = get_authorized_business(data.get("business_id"), edit=True)
    if error:
        return error
    source_id = valid_uuid(data.get("source_warehouse_id"))
    destination_id = valid_uuid(data.get("destination_warehouse_id"))
    product_id = valid_uuid(data.get("product_id"))
    source = db.session.get(INVWarehouse, source_id) if source_id else None
    destination = db.session.get(INVWarehouse, destination_id) if destination_id else None
    product = db.session.get(INVProduct, product_id) if product_id else None
    if (not source or source.business_id != business.id or not destination or destination.business_id != business.id
            or not product or product.business_id != business.id or source.id == destination.id):
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Source, destination and product must be valid and distinct"}), 400
    quantity, quantity_error = decimal_value(data.get("quantity"), "quantity")
    if quantity_error or quantity <= 0:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": quantity_error or "quantity must be greater than zero"}), 400
    source_balance = stock_balance(business.id, source.id, product.id)
    available = Decimal(str(source_balance.quantity)) - Decimal(str(source_balance.reserved_quantity))
    if available < quantity:
        return jsonify(error={"code": "INSUFFICIENT_STOCK", "message": "Available source stock is insufficient"}), 409
    source_balance.quantity = Decimal(str(source_balance.quantity)) - quantity
    destination_balance = stock_balance(business.id, destination.id, product.id)
    destination_balance.quantity = Decimal(str(destination_balance.quantity)) + quantity
    transfer = INVStockTransfer(business_id=business.id, source_warehouse_id=source.id,
                                destination_warehouse_id=destination.id, product_id=product.id,
                                quantity=quantity, status="completed", created_by_user_id=current.user_id)
    db.session.add(transfer)
    db.session.flush()
    db.session.add(INVStockMovement(business_id=business.id, warehouse_id=source.id, product_id=product.id,
                                    movement_type="transfer_out", quantity_delta=-quantity,
                                    reference_type="stock_transfer", reference_id=transfer.id,
                                    created_by_user_id=current.user_id))
    db.session.add(INVStockMovement(business_id=business.id, warehouse_id=destination.id, product_id=product.id,
                                    movement_type="transfer_in", quantity_delta=quantity,
                                    reference_type="stock_transfer", reference_id=transfer.id,
                                    created_by_user_id=current.user_id))
    log_bos_event(business.id, current.user_id, "inventory_stock_transferred", "inventory_stock_transfer", transfer.id)
    db.session.commit()
    return jsonify(transfer={"id": str(transfer.id), "status": transfer.status,
                             "quantity": str(transfer.quantity)}), 201


@inventory_blueprint.route("/inventory-sales/purchase-orders", methods=["GET", "POST"])
def purchase_orders():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(PROCPurchaseOrder).filter_by(business_id=business.id).order_by(PROCPurchaseOrder.created_at.desc()).all()
        return jsonify(purchase_orders=[{"id": str(row.id), "order_number": row.order_number,
                                         "supplier_name": row.supplier_name, "status": row.status,
                                         "total_amount": str(row.total_amount)} for row in rows])
    data, error = body()
    if error:
        return error
    warehouse_id = valid_uuid(data.get("warehouse_id"))
    warehouse = db.session.get(INVWarehouse, warehouse_id) if warehouse_id else None
    supplier = str(data.get("supplier_name") or "").strip()[:180]
    order_number = str(data.get("order_number") or "").strip().upper()[:64]
    lines = data.get("lines")
    if not warehouse or warehouse.business_id != business.id or not supplier or not order_number or not isinstance(lines, list) or not lines:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "warehouse, supplier, order_number and lines are required"}), 400
    if db.session.query(PROCPurchaseOrder).filter_by(business_id=business.id, order_number=order_number).first():
        return jsonify(error={"code": "CONFLICT", "message": "Purchase order number already exists"}), 409
    row = PROCPurchaseOrder(business_id=business.id, warehouse_id=warehouse.id,
                            supplier_name=supplier, order_number=order_number,
                            created_by_user_id=current.user_id)
    db.session.add(row)
    db.session.flush()
    total = Decimal("0")
    for index, raw in enumerate(lines):
        if not isinstance(raw, dict):
            return jsonify(error={"code": "VALIDATION_ERROR", "message": f"Line {index + 1} is invalid"}), 400
        product_id = valid_uuid(raw.get("product_id"))
        product = db.session.get(INVProduct, product_id) if product_id else None
        if not product or product.business_id != business.id:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": f"Line {index + 1} has an invalid product"}), 400
        quantity, quantity_error = decimal_value(raw.get("quantity"), "quantity")
        cost, cost_error = decimal_value(raw.get("unit_cost"), "unit_cost")
        if quantity_error or cost_error or quantity <= 0:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": quantity_error or cost_error or "quantity must be greater than zero"}), 400
        db.session.add(PROCPurchaseOrderLine(purchase_order_id=row.id, product_id=product.id,
                                             quantity=quantity, unit_cost=cost))
        total += quantity * cost
    row.total_amount = total
    log_bos_event(business.id, current.user_id, "procurement_purchase_order_created", "procurement_purchase_order", row.id)
    db.session.commit()
    return jsonify(purchase_order={"id": str(row.id), "order_number": row.order_number,
                                   "status": row.status, "total_amount": str(row.total_amount)}), 201


@inventory_blueprint.post("/inventory-sales/purchase-orders/<purchase_order_id>/receive")
def receive_purchase_order(purchase_order_id):
    po_id = valid_uuid(purchase_order_id)
    po = db.session.get(PROCPurchaseOrder, po_id) if po_id else None
    if not po:
        return jsonify(error={"code": "NOT_FOUND", "message": "Purchase order not found"}), 404
    current, business, error = get_authorized_business(po.business_id, edit=True)
    if error:
        return error
    data, error = body()
    if error:
        return error
    receipt_number = str(data.get("receipt_number") or "").strip().upper()[:64]
    lines = data.get("lines")
    if not receipt_number or not isinstance(lines, list) or not lines:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "receipt_number and lines are required"}), 400
    if db.session.query(INVGoodsReceipt).filter_by(business_id=business.id, receipt_number=receipt_number).first():
        return jsonify(error={"code": "CONFLICT", "message": "Goods receipt number already exists"}), 409
    po_lines = db.session.query(PROCPurchaseOrderLine).filter_by(purchase_order_id=po.id).all()
    po_line_map = {str(line.id): line for line in po_lines}
    receipt = INVGoodsReceipt(business_id=business.id, purchase_order_id=po.id,
                              warehouse_id=po.warehouse_id, receipt_number=receipt_number,
                              status="approved", created_by_user_id=current.user_id)
    db.session.add(receipt)
    db.session.flush()
    for index, raw in enumerate(lines):
        if not isinstance(raw, dict):
            return jsonify(error={"code": "VALIDATION_ERROR", "message": f"Line {index + 1} is invalid"}), 400
        po_line = po_line_map.get(str(raw.get("purchase_order_line_id") or ""))
        quantity, quantity_error = decimal_value(raw.get("quantity"), "quantity")
        if quantity_error or not po_line or quantity <= 0:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": quantity_error or f"Line {index + 1} is invalid"}), 400
        already_received = Decimal(str(po_line.received_quantity))
        ordered = Decimal(str(po_line.quantity))
        if already_received + quantity > ordered:
            return jsonify(error={"code": "CONFLICT", "message": f"Line {index + 1} exceeds the purchase order quantity"}), 409
        po_line.received_quantity = already_received + quantity
        db.session.add(INVGoodsReceiptLine(receipt_id=receipt.id, purchase_order_line_id=po_line.id, quantity=quantity))
        balance = stock_balance(business.id, po.warehouse_id, po_line.product_id)
        balance.quantity = Decimal(str(balance.quantity)) + quantity
        db.session.add(INVStockMovement(business_id=business.id, warehouse_id=po.warehouse_id,
                                        product_id=po_line.product_id, movement_type="goods_receipt",
                                        quantity_delta=quantity, reference_type="goods_receipt",
                                        reference_id=receipt.id, created_by_user_id=current.user_id))
    po.status = "received" if all(Decimal(str(line.received_quantity)) == Decimal(str(line.quantity)) for line in po_lines) else "partially_received"
    log_bos_event(business.id, current.user_id, "inventory_goods_received", "inventory_goods_receipt", receipt.id)
    db.session.commit()
    return jsonify(receipt={"id": str(receipt.id), "receipt_number": receipt.receipt_number,
                            "status": receipt.status}), 201


@inventory_blueprint.route("/inventory-sales/sales-orders", methods=["GET", "POST"])
def sales_orders():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(SalesOrder).filter_by(business_id=business.id).order_by(SalesOrder.created_at.desc()).all()
        return jsonify(sales_orders=[{"id": str(row.id), "order_number": row.order_number,
                                      "customer_name": row.customer_name, "status": row.status,
                                      "total_amount": str(row.total_amount)} for row in rows])
    data, error = body()
    if error:
        return error
    warehouse_id = valid_uuid(data.get("warehouse_id"))
    warehouse = db.session.get(INVWarehouse, warehouse_id) if warehouse_id else None
    customer = str(data.get("customer_name") or "").strip()[:180]
    order_number = str(data.get("order_number") or "").strip().upper()[:64]
    lines = data.get("lines")
    if not warehouse or warehouse.business_id != business.id or not customer or not order_number or not isinstance(lines, list) or not lines:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "warehouse, customer, order_number and lines are required"}), 400
    if db.session.query(SalesOrder).filter_by(business_id=business.id, order_number=order_number).first():
        return jsonify(error={"code": "CONFLICT", "message": "Sales order number already exists"}), 409
    row = SalesOrder(business_id=business.id, warehouse_id=warehouse.id,
                     customer_name=customer, order_number=order_number,
                     created_by_user_id=current.user_id)
    db.session.add(row)
    db.session.flush()
    total = Decimal("0")
    for index, raw in enumerate(lines):
        if not isinstance(raw, dict):
            return jsonify(error={"code": "VALIDATION_ERROR", "message": f"Line {index + 1} is invalid"}), 400
        product_id = valid_uuid(raw.get("product_id"))
        product = db.session.get(INVProduct, product_id) if product_id else None
        if not product or product.business_id != business.id:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": f"Line {index + 1} has an invalid product"}), 400
        quantity, quantity_error = decimal_value(raw.get("quantity"), "quantity")
        price, price_error = decimal_value(raw.get("unit_price", product.sale_price), "unit_price")
        if quantity_error or price_error or quantity <= 0:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": quantity_error or price_error or "quantity must be greater than zero"}), 400
        db.session.add(SalesOrderLine(sales_order_id=row.id, product_id=product.id,
                                      quantity=quantity, unit_price=price))
        total += quantity * price
    row.total_amount = total
    log_bos_event(business.id, current.user_id, "sales_order_created", "sales_order", row.id)
    db.session.commit()
    return jsonify(sales_order={"id": str(row.id), "order_number": row.order_number,
                                "status": row.status, "total_amount": str(row.total_amount)}), 201


@inventory_blueprint.post("/inventory-sales/sales-orders/<sales_order_id>/reserve")
def reserve_sales_order(sales_order_id):
    so_id = valid_uuid(sales_order_id)
    order = db.session.get(SalesOrder, so_id) if so_id else None
    if not order:
        return jsonify(error={"code": "NOT_FOUND", "message": "Sales order not found"}), 404
    current, business, error = get_authorized_business(order.business_id, edit=True)
    if error:
        return error
    if order.status not in {"draft", "confirmed"}:
        return jsonify(error={"code": "CONFLICT", "message": "Sales order cannot be reserved from its current status"}), 409
    for line in db.session.query(SalesOrderLine).filter_by(sales_order_id=order.id).all():
        balance = stock_balance(order.business_id, order.warehouse_id, line.product_id)
        available = Decimal(str(balance.quantity)) - Decimal(str(balance.reserved_quantity))
        quantity = Decimal(str(line.quantity))
        if available < quantity:
            return jsonify(error={"code": "INSUFFICIENT_STOCK", "message": "Available stock is insufficient for reservation"}), 409
    for line in db.session.query(SalesOrderLine).filter_by(sales_order_id=order.id).all():
        balance = stock_balance(order.business_id, order.warehouse_id, line.product_id)
        balance.reserved_quantity = Decimal(str(balance.reserved_quantity)) + Decimal(str(line.quantity))
    order.status = "reserved"
    log_bos_event(business.id, current.user_id, "sales_order_reserved", "sales_order", order.id)
    db.session.commit()
    return jsonify(sales_order={"id": str(order.id), "status": order.status})


@inventory_blueprint.post("/inventory-sales/sales-orders/<sales_order_id>/dispatch")
def dispatch_sales_order(sales_order_id):
    so_id = valid_uuid(sales_order_id)
    order = db.session.get(SalesOrder, so_id) if so_id else None
    if not order:
        return jsonify(error={"code": "NOT_FOUND", "message": "Sales order not found"}), 404
    current, business, error = get_authorized_business(order.business_id, edit=True)
    if error:
        return error
    if order.status != "reserved":
        return jsonify(error={"code": "CONFLICT", "message": "Sales order must be reserved before dispatch"}), 409
    for line in db.session.query(SalesOrderLine).filter_by(sales_order_id=order.id).all():
        balance = stock_balance(order.business_id, order.warehouse_id, line.product_id)
        quantity = Decimal(str(line.quantity))
        balance.quantity = Decimal(str(balance.quantity)) - quantity
        balance.reserved_quantity = Decimal(str(balance.reserved_quantity)) - quantity
        db.session.add(INVStockMovement(business_id=order.business_id, warehouse_id=order.warehouse_id,
                                        product_id=line.product_id, movement_type="sales_dispatch",
                                        quantity_delta=-quantity, reference_type="sales_order",
                                        reference_id=order.id, created_by_user_id=current.user_id))
    order.status = "dispatched"
    log_bos_event(business.id, current.user_id, "sales_order_dispatched", "sales_order", order.id)
    db.session.commit()
    return jsonify(sales_order={"id": str(order.id), "status": order.status})


@inventory_blueprint.get("/inventory-sales/dashboard")
def dashboard():
    business_id = request.args.get("business_id")
    current, business, error = get_authorized_business(business_id)
    if error:
        return error
    products = db.session.query(INVProduct).filter_by(business_id=business.id, status="active").count()
    warehouses = db.session.query(INVWarehouse).filter_by(business_id=business.id, status="active").count()
    purchase_orders = db.session.query(PROCPurchaseOrder).filter_by(business_id=business.id).count()
    sales_orders = db.session.query(SalesOrder).filter_by(business_id=business.id).count()
    low_stock = 0
    for balance in db.session.query(INVStockBalance).filter_by(business_id=business.id).all():
        product = db.session.get(INVProduct, balance.product_id)
        if product and Decimal(str(balance.quantity)) <= Decimal(str(product.reorder_level)):
            low_stock += 1
    return jsonify(dashboard={"products": products, "warehouses": warehouses,
                              "purchase_orders": purchase_orders, "sales_orders": sales_orders,
                              "low_stock": low_stock})
