"""Tests for BOM, Production Orders, Material Consumption, and Quality Inspection workflow."""

from decimal import Decimal

from fastapi.testclient import TestClient

from app.core.constants import RoleName


def test_full_manufacturing_workflow_from_procurement_to_finished_goods(
    client: TestClient,
    user_factory,
    auth_headers_for,
) -> None:
    """End-to-end: Supplier -> PO -> GRN -> RM Stock -> BOM -> WO -> Consumption -> QC -> FG Stock."""
    inv = user_factory(
        email="inv@smartfactory.com",
        username="invmgr",
        role_name=RoleName.INVENTORY_MANAGER,
    )
    prod_mgr = user_factory(
        email="prod@smartfactory.com",
        username="prodmgr",
        role_name=RoleName.PRODUCTION_MANAGER,
    )
    qa = user_factory(
        email="qa@smartfactory.com",
        username="qainspector",
        role_name=RoleName.QUALITY_INSPECTOR,
    )
    inv_h = auth_headers_for(inv)
    prod_h = auth_headers_for(prod_mgr)
    qa_h = auth_headers_for(qa)

    # 1. Setup Supplier, Raw Materials, and Finished Product
    sup = client.post(
        "/api/v1/suppliers",
        headers=inv_h,
        json={"code": "SUP-MFG-01", "name": "Precision Alloys"},
    ).json()
    rm_frame = client.post(
        "/api/v1/inventory/raw-materials",
        headers=inv_h,
        json={"sku": "RM-FRAME", "name": "Alloy Frame", "unit_of_measure": "pcs", "unit_cost": "15"},
    ).json()
    rm_motor = client.post(
        "/api/v1/inventory/raw-materials",
        headers=inv_h,
        json={"sku": "RM-MOTOR", "name": "Stepper Motor", "unit_of_measure": "pcs", "unit_cost": "30"},
    ).json()
    fg_robot = client.post(
        "/api/v1/inventory/products",
        headers=inv_h,
        json={"sku": "FG-ARM-X1", "name": "Robotic Arm X1", "unit_of_measure": "pcs"},
    ).json()

    # 2. Procure & Receive raw materials (20 frames, 40 motors)
    po = client.post(
        "/api/v1/purchase-orders",
        headers=inv_h,
        json={
            "supplier_id": sup["id"],
            "items": [
                {"raw_material_id": rm_frame["id"], "quantity_ordered": "20"},
                {"raw_material_id": rm_motor["id"], "quantity_ordered": "40"},
            ],
        },
    ).json()
    client.post(f"/api/v1/purchase-orders/{po['id']}/approve", headers=inv_h)
    po_items = {item["raw_material_id"]: item["id"] for item in po["items"]}
    grn = client.post(
        "/api/v1/goods-receipts",
        headers=inv_h,
        json={
            "purchase_order_id": po["id"],
            "items": [
                {"purchase_order_item_id": po_items[rm_frame["id"]], "quantity_received": "20"},
                {"purchase_order_item_id": po_items[rm_motor["id"]], "quantity_received": "40"},
            ],
        },
    )
    assert grn.status_code == 201

    # 3. Create BOM: 1 Robotic Arm X1 = 1 Alloy Frame + 2 Stepper Motors
    bom_res = client.post(
        "/api/v1/boms",
        headers=prod_h,
        json={
            "product_id": fg_robot["id"],
            "version": "1.0",
            "name": "Robotic Arm X1 Standard BOM",
            "items": [
                {"raw_material_id": rm_frame["id"], "quantity_per_unit": "1"},
                {"raw_material_id": rm_motor["id"], "quantity_per_unit": "2"},
            ],
        },
    )
    assert bom_res.status_code == 201
    bom = bom_res.json()

    # 4. Schedule Production Order for 10 units -> consumes 10 frames, 20 motors
    wo_res = client.post(
        "/api/v1/production-orders",
        headers=prod_h,
        json={
            "product_id": fg_robot["id"],
            "bom_id": bom["id"],
            "quantity_planned": "10",
            "notes": "Batch 01",
        },
    )
    assert wo_res.status_code == 201
    wo = wo_res.json()
    assert wo["status"] == "PLANNED"

    # Cannot consume before starting
    assert client.post(f"/api/v1/production-orders/{wo['id']}/consume-materials", headers=prod_h).status_code == 422

    # Start Production Order
    start_res = client.post(f"/api/v1/production-orders/{wo['id']}/start", headers=prod_h)
    assert start_res.status_code == 200
    assert start_res.json()["status"] == "IN_PROGRESS"

    # Cannot complete before consuming materials
    assert (
        client.post(
            f"/api/v1/production-orders/{wo['id']}/complete",
            headers=prod_h,
            json={"quantity_produced": "10"},
        ).status_code
        == 422
    )

    # Consume standard BOM materials
    consume_res = client.post(
        f"/api/v1/production-orders/{wo['id']}/consume-materials",
        headers=prod_h,
    )
    assert consume_res.status_code == 200
    consumed_wo = consume_res.json()
    assert consumed_wo["bom_consumed"] is True
    assert len(consumed_wo["consumptions"]) == 2

    # Duplicate BOM consumption must be blocked (409)
    dup_consume = client.post(
        f"/api/v1/production-orders/{wo['id']}/consume-materials",
        headers=prod_h,
    )
    assert dup_consume.status_code == 409

    # Verify Raw Material stock decreased accurately (20->10 frames, 40->20 motors)
    frame_after = client.get(f"/api/v1/inventory/raw-materials/{rm_frame['id']}", headers=inv_h).json()
    motor_after = client.get(f"/api/v1/inventory/raw-materials/{rm_motor['id']}", headers=inv_h).json()
    assert Decimal(frame_after["current_stock"]) == Decimal("10.0000")
    assert Decimal(motor_after["current_stock"]) == Decimal("20.0000")

    # 5. Complete Production Order with 10 produced units
    complete_res = client.post(
        f"/api/v1/production-orders/{wo['id']}/complete",
        headers=prod_h,
        json={"quantity_produced": "10"},
    )
    assert complete_res.status_code == 200
    assert complete_res.json()["status"] == "COMPLETED"
    assert Decimal(complete_res.json()["quantity_pending_qc"]) == Decimal("10.0000")

    # 6. Quality Inspection: 8 passed, 1 failed, 1 scrapped = 10 inspected
    qc_res = client.post(
        "/api/v1/quality-inspections",
        headers=qa_h,
        json={
            "production_order_id": wo["id"],
            "quantity_inspected": "10",
            "quantity_passed": "8",
            "quantity_failed": "1",
            "quantity_scrapped": "1",
            "defect_notes": "2 units failed torque calibration",
            "idempotency_key": "QC-WO1-FINAL",
        },
    )
    assert qc_res.status_code == 201
    qc = qc_res.json()
    assert qc["result"] == "PARTIAL_PASS"

    # Duplicate QC inspection with same idempotency_key blocked (409)
    dup_qc = client.post(
        "/api/v1/quality-inspections",
        headers=qa_h,
        json={
            "production_order_id": wo["id"],
            "quantity_inspected": "1",
            "quantity_passed": "1",
            "idempotency_key": "QC-WO1-FINAL",
        },
    )
    assert dup_qc.status_code == 409

    # Inspecting beyond remaining produced quantity fails (422)
    over_qc = client.post(
        "/api/v1/quality-inspections",
        headers=qa_h,
        json={
            "production_order_id": wo["id"],
            "quantity_inspected": "1",
            "quantity_passed": "1",
        },
    )
    assert over_qc.status_code == 422

    # 7. Finished Goods Inventory now reflects the 8 passed units + ledger entry
    fg_after = client.get(f"/api/v1/inventory/products/{fg_robot['id']}", headers=inv_h).json()
    assert Decimal(fg_after["current_stock"]) == Decimal("8.0000")

    fg_ledger = client.get(
        f"/api/v1/inventory/transactions?product_id={fg_robot['id']}&transaction_type=PRODUCTION_OUTPUT",
        headers=inv_h,
    ).json()
    assert fg_ledger["meta"]["total"] == 1
    assert Decimal(fg_ledger["items"][0]["quantity"]) == Decimal("8.0000")
    assert fg_ledger["items"][0]["reference_type"] == "QUALITY_INSPECTION"


def test_atomic_rollback_when_production_material_unavailable(
    client: TestClient,
    user_factory,
    auth_headers_for,
) -> None:
    """If any BOM raw material is short, consumption fails and NO raw materials are deducted."""
    admin = user_factory(
        email="admin@smartfactory.com",
        username="sysadmin",
        role_name=RoleName.ADMIN,
    )
    h = auth_headers_for(admin)

    rm_ok = client.post(
        "/api/v1/inventory/raw-materials",
        headers=h,
        json={"sku": "RM-PLENTY", "name": "Plentiful Part", "initial_stock": "100"},
    ).json()
    rm_short = client.post(
        "/api/v1/inventory/raw-materials",
        headers=h,
        json={"sku": "RM-SCARCE", "name": "Scarce Part", "initial_stock": "3"},
    ).json()
    prod = client.post(
        "/api/v1/inventory/products",
        headers=h,
        json={"sku": "FG-TEST-01", "name": "Test Assembly"},
    ).json()
    bom = client.post(
        "/api/v1/boms",
        headers=h,
        json={
            "product_id": prod["id"],
            "name": "Test BOM",
            "items": [
                {"raw_material_id": rm_ok["id"], "quantity_per_unit": "2"},
                {"raw_material_id": rm_short["id"], "quantity_per_unit": "1"},
            ],
        },
    ).json()

    wo = client.post(
        "/api/v1/production-orders",
        headers=h,
        json={"product_id": prod["id"], "bom_id": bom["id"], "quantity_planned": "5"},
    ).json()
    client.post(f"/api/v1/production-orders/{wo['id']}/start", headers=h)

    # Requires 10 of RM-PLENTY (available 100) and 5 of RM-SCARCE (available 3) -> MUST FAIL ATOMICALLY
    fail_res = client.post(
        f"/api/v1/production-orders/{wo['id']}/consume-materials",
        headers=h,
    )
    assert fail_res.status_code == 422
    assert "Insufficient stock" in fail_res.json()["error"]["message"]

    # Confirm RM-PLENTY was NOT deducted (still 100) and bom_consumed remains False
    rm_ok_check = client.get(f"/api/v1/inventory/raw-materials/{rm_ok['id']}", headers=h).json()
    assert Decimal(rm_ok_check["current_stock"]) == Decimal("100.0000")
    wo_check = client.get(f"/api/v1/production-orders/{wo['id']}", headers=h).json()
    assert wo_check["bom_consumed"] is False
    assert wo_check["consumptions"] == []


def test_quality_validation_and_production_qc_rbac(
    client: TestClient,
    user_factory,
    auth_headers_for,
) -> None:
    """Enforces QC quantity balance validation and strict RBAC between Production and QC roles."""
    inv = user_factory(email="inv3@smartfactory.com", username="inv3", role_name=RoleName.INVENTORY_MANAGER)
    prod = user_factory(email="prod3@smartfactory.com", username="prod3", role_name=RoleName.PRODUCTION_MANAGER)
    qa = user_factory(email="qa3@smartfactory.com", username="qa3", role_name=RoleName.QUALITY_INSPECTOR)
    maint = user_factory(email="maint3@smartfactory.com", username="maint3", role_name=RoleName.MAINTENANCE_MANAGER)

    rm = client.post(
        "/api/v1/inventory/raw-materials",
        headers=auth_headers_for(inv),
        json={"sku": "RM-QC-1", "name": "Sheet", "initial_stock": "50"},
    ).json()
    fg = client.post(
        "/api/v1/inventory/products",
        headers=auth_headers_for(inv),
        json={"sku": "FG-QC-1", "name": "Panel"},
    ).json()
    bom = client.post(
        "/api/v1/boms",
        headers=auth_headers_for(prod),
        json={
            "product_id": fg["id"],
            "name": "Panel BOM",
            "items": [{"raw_material_id": rm["id"], "quantity_per_unit": "1"}],
        },
    ).json()
    wo = client.post(
        "/api/v1/production-orders",
        headers=auth_headers_for(prod),
        json={"product_id": fg["id"], "bom_id": bom["id"], "quantity_planned": "5"},
    ).json()
    client.post(f"/api/v1/production-orders/{wo['id']}/start", headers=auth_headers_for(prod))
    client.post(f"/api/v1/production-orders/{wo['id']}/consume-materials", headers=auth_headers_for(prod))
    client.post(
        f"/api/v1/production-orders/{wo['id']}/complete",
        headers=auth_headers_for(prod),
        json={"quantity_produced": "5"},
    )

    # Unbalanced QC quantities must fail validation (422)
    bad_qc = client.post(
        "/api/v1/quality-inspections",
        headers=auth_headers_for(qa),
        json={
            "production_order_id": wo["id"],
            "quantity_inspected": "5",
            "quantity_passed": "3",
            "quantity_failed": "1",
            "quantity_scrapped": "0",
        },
    )
    assert bad_qc.status_code == 422

    # Production Manager cannot create QC inspections; Quality Inspector cannot create BOM/WO
    assert (
        client.post(
            "/api/v1/quality-inspections",
            headers=auth_headers_for(prod),
            json={"production_order_id": wo["id"], "quantity_inspected": "5", "quantity_passed": "5"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/production-orders",
            headers=auth_headers_for(qa),
            json={"product_id": fg["id"], "bom_id": bom["id"], "quantity_planned": "1"},
        ).status_code
        == 403
    )
    assert client.get("/api/v1/production-orders", headers=auth_headers_for(maint)).status_code == 403
    assert client.get("/api/v1/quality-inspections", headers=auth_headers_for(maint)).status_code == 403
