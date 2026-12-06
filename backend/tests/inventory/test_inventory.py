import sys
import uuid
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[2]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app import create_app
from app.auth.passwords import hash_password
from app.extensions import db
from app.models import User
from app.organizations.models import Organization, OrganizationMembership
from app.businesses.models import Business, BusinessMembership
from app.inventory_sales.models import PROCPurchaseOrderLine


def add_user(app, email):
    with app.app_context():
        user = User(email=email, normalized_email=email.lower(),
                    password_hash=hash_password("A-long-safe-passphrase"), account_status="active")
        db.session.add(user)
        db.session.commit()
        return str(user.id)


def add_business(app, owner_id, reference):
    with app.app_context():
        owner = db.session.get(User, uuid.UUID(owner_id))
        organization = Organization(organization_reference=f"ORG-{reference}", name=f"Organization {reference}", created_by_user_id=owner.id)
        db.session.add(organization)
        db.session.flush()
        db.session.add(OrganizationMembership(organization_id=organization.id, user_id=owner.id, membership_status="active"))
        business = Business(business_reference=f"BUS-{reference}", organization_id=organization.id,
                            name=f"Business {reference}", created_by_user_id=owner.id)
        db.session.add(business)
        db.session.flush()
        db.session.add(BusinessMembership(business_id=business.id, user_id=owner.id, membership_status="active"))
        db.session.commit()
        return str(business.id)


def login(client, email):
    response = client.post("/api/v1/auth/login", json={"email": email, "password": "A-long-safe-passphrase"})
    assert response.status_code == 200


def test_purchase_receipt_and_sale_reservation():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    owner_id = add_user(app, "inventory-owner@example.com")
    business_id = add_business(app, owner_id, "INVENTORY")
    client = app.test_client()
    login(client, "inventory-owner@example.com")

    warehouse = client.post("/api/v1/inventory-sales/warehouses", json={
        "business_id": business_id, "code": "MAIN", "name": "Main Warehouse"
    })
    assert warehouse.status_code == 201
    warehouse_id = warehouse.get_json()["warehouse"]["id"]

    product = client.post("/api/v1/inventory-sales/products", json={
        "business_id": business_id, "sku": "ITEM-001", "name": "Test Item",
        "product_type": "goods", "sale_price": "150", "purchase_cost": "100",
        "reorder_level": "5"
    })
    assert product.status_code == 201
    product_id = product.get_json()["product"]["id"]

    purchase = client.post("/api/v1/inventory-sales/purchase-orders", json={
        "business_id": business_id, "warehouse_id": warehouse_id,
        "supplier_name": "Test Supplier", "order_number": "PO-001",
        "lines": [{"product_id": product_id, "quantity": "10", "unit_cost": "100"}]
    })
    assert purchase.status_code == 201
    purchase_id = purchase.get_json()["purchase_order"]["id"]

    purchase_detail = client.get(f"/api/v1/inventory-sales/purchase-orders?business_id={business_id}")
    assert purchase_detail.status_code == 200

    po_detail = client.get(f"/api/v1/inventory-sales/purchase-orders?business_id={business_id}")
    purchase_rows = po_detail.get_json()["purchase_orders"]
    assert purchase_rows[0]["order_number"] == "PO-001"

    with app.app_context():
        po_line = db.session.query(PROCPurchaseOrderLine).filter_by(purchase_order_id=uuid.UUID(purchase_id)).first()
        po_line_id = str(po_line.id)
    receipt = client.post(f"/api/v1/inventory-sales/purchase-orders/{purchase_id}/receive", json={
        "receipt_number": "GRN-001",
        "lines": [{"purchase_order_line_id": po_line_id, "quantity": "10"}]
    })
    assert receipt.status_code == 201

    sale = client.post("/api/v1/inventory-sales/sales-orders", json={
        "business_id": business_id, "warehouse_id": warehouse_id,
        "customer_name": "Test Customer", "order_number": "SO-001",
        "lines": [{"product_id": product_id, "quantity": "3", "unit_price": "150"}]
    })
    assert sale.status_code == 201
    sale_id = sale.get_json()["sales_order"]["id"]
    reserve = client.post(f"/api/v1/inventory-sales/sales-orders/{sale_id}/reserve")
    assert reserve.status_code == 200


def test_inventory_business_isolation():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    owner_id = add_user(app, "inventory-alpha@example.com")
    outsider_id = add_user(app, "inventory-outsider@example.com")
    business_id = add_business(app, owner_id, "ALPHA-INV")
    client = app.test_client()
    login(client, "inventory-outsider@example.com")
    response = client.get(f"/api/v1/inventory-sales/dashboard?business_id={business_id}")
    assert response.status_code == 404
