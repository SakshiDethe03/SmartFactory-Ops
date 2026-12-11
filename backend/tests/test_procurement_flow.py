"""Tests for Suppliers, Purchase Orders, and Goods Receipt -> Inventory workflow."""

from decimal import Decimal

from fastapi.testclient import TestClient

from app.core.constants import RoleName


def test_end_to_end_procurement_to_inventory_workflow(
    client: TestClient,
    user_factory,
    auth_headers_for,
) -> None:
    """Supplier -> PO (DRAFT -> APPROVED) -> Partial & Final GRN -> Raw Material Inventory & Ledger."""
    inv = user_factory(
        email="buyer@smartfactory.com",
        username="buyer1",
        role_name=RoleName.INVENTORY_MANAGER,
    )
    headers = auth_headers_for(inv)

    # 1. Create Supplier
    sup_res = client.post(
        "/api/v1/suppliers",
        headers=headers,
        json={
            "code": "sup-apex-01",
            "name": "Apex Metals Ltd",
            "contact_person": "Asha Nair",
            "email": "sales@apexmetals.com",
            "lead_time_days": 5,
        },
    )
    assert sup_res.status_code == 201
    supplier = sup_res.json()
    assert supplier["code"] == "SUP-APEX-01"

    # 2. Create two Raw Materials starting at 0 stock
    rm1 = client.post(
        "/api/v1/inventory/raw-materials",
        headers=headers,
        json={"sku": "RM-STEEL-BAR", "name": "Steel Bar", "unit_cost": "10.00"},
    ).json()
    rm2 = client.post(
        "/api/v1/inventory/raw-materials",
        headers=headers,
        json={"sku": "RM-RESIN-01", "name": "Epoxy Resin", "unit_cost": "25.00"},
    ).json()

    # 3. Create Purchase Order in DRAFT
    po_res = client.post(
        "/api/v1/purchase-orders",
        headers=headers,
        json={
            "supplier_id": supplier["id"],
            "notes": "Q4 replenishment",
            "items": [
                {"raw_material_id": rm1["id"], "quantity_ordered": "100", "unit_price": "9.50"},
                {"raw_material_id": rm2["id"], "quantity_ordered": "40"},
            ],
        },
    )
    assert po_res.status_code == 201
    po = po_res.json()
    assert po["status"] == "DRAFT"
    assert Decimal(po["total_amount"]) == Decimal("1950.0000")  # 100*9.5 + 40*25

    po_item_1 = next(i for i in po["items"] if i["raw_material_id"] == rm1["id"])
    po_item_2 = next(i for i in po["items"] if i["raw_material_id"] == rm2["id"])

    # Cannot receive goods while PO is still DRAFT
    draft_grn = client.post(
        "/api/v1/goods-receipts",
        headers=headers,
        json={
            "purchase_order_id": po["id"],
            "items": [{"purchase_order_item_id": po_item_1["id"], "quantity_received": "50"}],
        },
    )
    assert draft_grn.status_code == 422

    # 4. Approve PO
    approve_res = client.post(f"/api/v1/purchase-orders/{po['id']}/approve", headers=headers)
    assert approve_res.status_code == 200
    assert approve_res.json()["status"] == "APPROVED"

    # 5. Record Partial Goods Receipt (60 of rm1, 40 of rm2)
    grn1_res = client.post(
        "/api/v1/goods-receipts",
        headers=headers,
        json={
            "purchase_order_id": po["id"],
            "idempotency_key": "GRN-REQ-001",
            "notes": "First truck arrival",
            "items": [
                {"purchase_order_item_id": po_item_1["id"], "quantity_received": "60"},
                {"purchase_order_item_id": po_item_2["id"], "quantity_received": "40"},
            ],
        },
    )
    assert grn1_res.status_code == 201
    grn1 = grn1_res.json()
    assert len(grn1["items"]) == 2

    # Duplicate GRN with same idempotency_key must fail with 409
    dup_grn = client.post(
        "/api/v1/goods-receipts",
        headers=headers,
        json={
            "purchase_order_id": po["id"],
            "idempotency_key": "GRN-REQ-001",
            "items": [{"purchase_order_item_id": po_item_1["id"], "quantity_received": "10"}],
        },
    )
    assert dup_grn.status_code == 409

    # Verify PO is PARTIALLY_RECEIVED and stock incremented accurately
    po_mid = client.get(f"/api/v1/purchase-orders/{po['id']}", headers=headers).json()
    assert po_mid["status"] == "PARTIALLY_RECEIVED"
    rm1_mid = client.get(f"/api/v1/inventory/raw-materials/{rm1['id']}", headers=headers).json()
    rm2_mid = client.get(f"/api/v1/inventory/raw-materials/{rm2['id']}", headers=headers).json()
    assert Decimal(rm1_mid["current_stock"]) == Decimal("60.0000")
    assert Decimal(rm2_mid["current_stock"]) == Decimal("40.0000")

    # Over-receipt attempt (> 40 remaining on rm1) must fail and roll back cleanly
    over_grn = client.post(
        "/api/v1/goods-receipts",
        headers=headers,
        json={
            "purchase_order_id": po["id"],
            "items": [{"purchase_order_item_id": po_item_1["id"], "quantity_received": "45"}],
        },
    )
    assert over_grn.status_code == 422

    # 6. Receive remaining 40 of rm1 -> PO transitions to RECEIVED
    grn2_res = client.post(
        "/api/v1/goods-receipts",
        headers=headers,
        json={
            "purchase_order_id": po["id"],
            "items": [{"purchase_order_item_id": po_item_1["id"], "quantity_received": "40"}],
        },
    )
    assert grn2_res.status_code == 201

    po_final = client.get(f"/api/v1/purchase-orders/{po['id']}", headers=headers).json()
    assert po_final["status"] == "RECEIVED"

    rm1_final = client.get(f"/api/v1/inventory/raw-materials/{rm1['id']}", headers=headers).json()
    assert Decimal(rm1_final["current_stock"]) == Decimal("100.0000")

    # Verify ledger records exist for receipts
    ledger = client.get(
        f"/api/v1/inventory/transactions?raw_material_id={rm1['id']}&transaction_type=RECEIPT",
        headers=headers,
    ).json()
    assert ledger["meta"]["total"] == 2
    assert Decimal(ledger["items"][0]["quantity_after"]) == Decimal("100.0000")
    assert Decimal(ledger["items"][1]["quantity_after"]) == Decimal("60.0000")


def test_purchase_order_edit_cancel_and_rbac_enforcement(
    client: TestClient,
    user_factory,
    auth_headers_for,
) -> None:
    """Validates PO draft editing, cancellation, and RBAC across non-inventory roles."""
    inv = user_factory(
        email="inv@smartfactory.com",
        username="inv",
        role_name=RoleName.INVENTORY_MANAGER,
    )
    qa = user_factory(
        email="qa@smartfactory.com",
        username="qa",
        role_name=RoleName.QUALITY_INSPECTOR,
    )
    maint = user_factory(
        email="maint@smartfactory.com",
        username="maint",
        role_name=RoleName.MAINTENANCE_MANAGER,
    )

    sup = client.post(
        "/api/v1/suppliers",
        headers=auth_headers_for(inv),
        json={"code": "SUP-002", "name": "Beta Plastics"},
    ).json()
    rm = client.post(
        "/api/v1/inventory/raw-materials",
        headers=auth_headers_for(inv),
        json={"sku": "RM-ABS-01", "name": "ABS Pellets", "unit_cost": "3.00"},
    ).json()

    po = client.post(
        "/api/v1/purchase-orders",
        headers=auth_headers_for(inv),
        json={
            "supplier_id": sup["id"],
            "items": [{"raw_material_id": rm["id"], "quantity_ordered": "50"}],
        },
    ).json()

    # Edit in DRAFT works
    edited = client.patch(
        f"/api/v1/purchase-orders/{po['id']}",
        headers=auth_headers_for(inv),
        json={
            "notes": "Updated qty",
            "items": [{"raw_material_id": rm["id"], "quantity_ordered": "80", "unit_price": "2.50"}],
        },
    )
    assert edited.status_code == 200
    assert Decimal(edited.json()["total_amount"]) == Decimal("200.0000")

    # Cancel PO works
    cancelled = client.post(
        f"/api/v1/purchase-orders/{po['id']}/cancel",
        headers=auth_headers_for(inv),
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "CANCELLED"

    # Cannot approve cancelled PO
    assert (
        client.post(
            f"/api/v1/purchase-orders/{po['id']}/approve",
            headers=auth_headers_for(inv),
        ).status_code
        == 422
    )

    # RBAC checks: QA can read POs & GRNs, cannot create PO/GRN; Maintenance cannot read POs/suppliers
    assert client.get("/api/v1/purchase-orders", headers=auth_headers_for(qa)).status_code == 200
    assert client.get("/api/v1/goods-receipts", headers=auth_headers_for(qa)).status_code == 200
    assert (
        client.post(
            "/api/v1/purchase-orders",
            headers=auth_headers_for(qa),
            json={"supplier_id": sup["id"], "items": [{"raw_material_id": rm["id"], "quantity_ordered": "10"}]},
        ).status_code
        == 403
    )
    assert client.get("/api/v1/suppliers", headers=auth_headers_for(maint)).status_code == 403
    assert client.get("/api/v1/purchase-orders", headers=auth_headers_for(maint)).status_code == 403
