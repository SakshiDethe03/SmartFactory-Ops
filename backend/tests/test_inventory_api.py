"""Tests for Inventory Management APIs: raw materials, finished products, adjustments, and ledger."""

from decimal import Decimal

from fastapi.testclient import TestClient

from app.core.constants import RoleName


def test_raw_material_crud_low_stock_and_opening_ledger(
    client: TestClient,
    user_factory,
    auth_headers_for,
) -> None:
    """Creating raw materials with initial stock logs ledger entries and supports low-stock filtering."""
    inv_mgr = user_factory(
        email="inv@smartfactory.com",
        username="invmgr",
        role_name=RoleName.INVENTORY_MANAGER,
    )
    headers = auth_headers_for(inv_mgr)

    # Create raw material above reorder level
    res1 = client.post(
        "/api/v1/inventory/raw-materials",
        headers=headers,
        json={
            "sku": "rm-alu-01",
            "name": "Aluminum Sheet 2mm",
            "category": "Metals",
            "unit_of_measure": "kg",
            "reorder_level": "50.0",
            "unit_cost": "6.50",
            "initial_stock": "120.0",
        },
    )
    assert res1.status_code == 201
    rm1 = res1.json()
    assert rm1["sku"] == "RM-ALU-01"
    assert Decimal(rm1["current_stock"]) == Decimal("120.0000")
    assert rm1["is_low_stock"] is False

    # Create raw material below reorder level
    res2 = client.post(
        "/api/v1/inventory/raw-materials",
        headers=headers,
        json={
            "sku": "RM-BOLT-09",
            "name": "M8 Steel Bolt",
            "category": "Fasteners",
            "unit_of_measure": "pcs",
            "reorder_level": "100.0",
            "unit_cost": "0.15",
            "initial_stock": "40.0",
        },
    )
    assert res2.status_code == 201
    assert res2.json()["is_low_stock"] is True

    # Filter low_stock_only=true
    low_res = client.get(
        "/api/v1/inventory/raw-materials?low_stock_only=true",
        headers=headers,
    )
    assert low_res.status_code == 200
    assert low_res.json()["meta"]["total"] == 1
    assert low_res.json()["items"][0]["sku"] == "RM-BOLT-09"

    # Opening stock must have created ledger transactions
    tx_res = client.get(
        f"/api/v1/inventory/transactions?item_type=RAW_MATERIAL&raw_material_id={rm1['id']}",
        headers=headers,
    )
    assert tx_res.status_code == 200
    assert tx_res.json()["meta"]["total"] == 1
    assert tx_res.json()["items"][0]["reference_type"] == "INITIAL_STOCK"
    assert Decimal(tx_res.json()["items"][0]["quantity_after"]) == Decimal("120.0000")


def test_stock_adjustments_prevent_negative_and_duplicate_deductions(
    client: TestClient,
    user_factory,
    auth_headers_for,
) -> None:
    """Adjustments enforce non-negative balances and idempotency keys."""
    admin = user_factory(
        email="admin@smartfactory.com",
        username="sysadmin",
        role_name=RoleName.ADMIN,
    )
    headers = auth_headers_for(admin)

    prod_res = client.post(
        "/api/v1/inventory/products",
        headers=headers,
        json={
            "sku": "FG-PUMP-500",
            "name": "Hydraulic Pump 500",
            "category": "Hydraulics",
            "unit_of_measure": "pcs",
            "minimum_stock_level": "10",
            "standard_cost": "150",
            "selling_price": "280",
            "initial_stock": "15",
        },
    )
    assert prod_res.status_code == 201
    prod_id = prod_res.json()["id"]

    # Valid OUT adjustment with idempotency_key
    adj_ok = client.post(
        f"/api/v1/inventory/products/{prod_id}/adjust",
        headers=headers,
        json={
            "direction": "OUT",
            "quantity": "5",
            "notes": "Sample dispatch correction",
            "idempotency_key": "ADJ-PUMP-001",
        },
    )
    assert adj_ok.status_code == 200
    assert Decimal(adj_ok.json()["quantity_before"]) == Decimal("15.0000")
    assert Decimal(adj_ok.json()["quantity_after"]) == Decimal("10.0000")

    # Duplicate idempotency_key must be rejected with 409
    adj_dup = client.post(
        f"/api/v1/inventory/products/{prod_id}/adjust",
        headers=headers,
        json={
            "direction": "OUT",
            "quantity": "5",
            "notes": "Retry duplicate deduction",
            "idempotency_key": "ADJ-PUMP-001",
        },
    )
    assert adj_dup.status_code == 409

    # Over-deduction resulting in negative stock must fail with 422
    adj_neg = client.post(
        f"/api/v1/inventory/products/{prod_id}/adjust",
        headers=headers,
        json={
            "direction": "OUT",
            "quantity": "11",
            "notes": "Excess deduction",
        },
    )
    assert adj_neg.status_code == 422
    assert adj_neg.json()["error"]["code"] == "BUSINESS_RULE_VIOLATION"

    # Confirm stock remains unchanged at 10
    get_prod = client.get(f"/api/v1/inventory/products/{prod_id}", headers=headers)
    assert Decimal(get_prod.json()["current_stock"]) == Decimal("10.0000")


def test_inventory_rbac_restrictions(
    client: TestClient,
    user_factory,
    auth_headers_for,
) -> None:
    """Only Admin and Inventory Manager can mutate inventory; Maintenance Manager cannot view ledger."""
    inv = user_factory(
        email="inv2@smartfactory.com",
        username="invmgr2",
        role_name=RoleName.INVENTORY_MANAGER,
    )
    prod_mgr = user_factory(
        email="prod@smartfactory.com",
        username="prodmgr",
        role_name=RoleName.PRODUCTION_MANAGER,
    )
    maint_mgr = user_factory(
        email="maint@smartfactory.com",
        username="maintmgr",
        role_name=RoleName.MAINTENANCE_MANAGER,
    )

    rm = client.post(
        "/api/v1/inventory/raw-materials",
        headers=auth_headers_for(inv),
        json={"sku": "RM-COPPER-1", "name": "Copper Coil", "initial_stock": "20"},
    ).json()

    # Production Manager can read inventory & ledger, but cannot write
    assert client.get("/api/v1/inventory/raw-materials", headers=auth_headers_for(prod_mgr)).status_code == 200
    assert client.get("/api/v1/inventory/transactions", headers=auth_headers_for(prod_mgr)).status_code == 200
    assert (
        client.post(
            "/api/v1/inventory/raw-materials",
            headers=auth_headers_for(prod_mgr),
            json={"sku": "RM-NOPE-1", "name": "Forbidden"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/inventory/raw-materials/{rm['id']}/adjust",
            headers=auth_headers_for(prod_mgr),
            json={"direction": "IN", "quantity": "5", "notes": "Not allowed"},
        ).status_code
        == 403
    )

    # Maintenance Manager cannot view transaction ledger
    assert client.get("/api/v1/inventory/transactions", headers=auth_headers_for(maint_mgr)).status_code == 403
