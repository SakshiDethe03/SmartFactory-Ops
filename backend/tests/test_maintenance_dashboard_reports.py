"""Tests for Machine Maintenance, Live Dashboard Analytics, and Operational Reports."""

from datetime import date, timedelta
from decimal import Decimal

from fastapi.testclient import TestClient

from app.core.constants import RoleName


def test_machine_maintenance_lifecycle_and_rbac(
    client: TestClient,
    user_factory,
    auth_headers_for,
) -> None:
    """Machine status tracks maintenance log lifecycle; RBAC restricts mutations to Maintenance/Admin."""
    maint = user_factory(
        email="maint@smartfactory.com",
        username="maintmgr",
        role_name=RoleName.MAINTENANCE_MANAGER,
    )
    prod = user_factory(
        email="prod@smartfactory.com",
        username="prodmgr",
        role_name=RoleName.PRODUCTION_MANAGER,
    )
    qa = user_factory(
        email="qa@smartfactory.com",
        username="qainsp",
        role_name=RoleName.QUALITY_INSPECTOR,
    )
    maint_h = auth_headers_for(maint)
    prod_h = auth_headers_for(prod)
    qa_h = auth_headers_for(qa)

    # 1. Register machine
    m_res = client.post(
        "/api/v1/maintenance/machines",
        headers=maint_h,
        json={
            "machine_code": "mch-cnc-01",
            "name": "5-Axis CNC Mill",
            "machine_type": "CNC Mill",
            "location": "Bay A",
            "serial_number": "SN-CNC-9001",
        },
    )
    assert m_res.status_code == 201
    machine = m_res.json()
    assert machine["machine_code"] == "MCH-CNC-01"
    assert machine["status"] == "OPERATIONAL"

    # RBAC: Production Manager can read machines, cannot create; QA cannot access maintenance
    assert client.get("/api/v1/maintenance/machines", headers=prod_h).status_code == 200
    assert (
        client.post(
            "/api/v1/maintenance/machines",
            headers=prod_h,
            json={"machine_code": "MCH-NO", "name": "Blocked", "machine_type": "Lathe"},
        ).status_code
        == 403
    )
    assert client.get("/api/v1/maintenance/machines", headers=qa_h).status_code == 403

    # 2. Schedule maintenance log
    log_res = client.post(
        "/api/v1/maintenance/logs",
        headers=maint_h,
        json={
            "machine_id": machine["id"],
            "maintenance_type": "PREVENTIVE",
            "priority": "HIGH",
            "title": "Spindle bearing lubrication & calibration",
            "scheduled_date": str(date.today() - timedelta(days=1)),
        },
    )
    assert log_res.status_code == 201
    log = log_res.json()
    assert log["status"] == "SCHEDULED"

    # Cannot complete before starting
    assert (
        client.post(
            f"/api/v1/maintenance/logs/{log['id']}/complete",
            headers=maint_h,
            json={"downtime_hours": "1", "cost": "50", "resolution_notes": "Too early"},
        ).status_code
        == 422
    )

    # 3. Start maintenance -> Machine becomes UNDER_MAINTENANCE
    start_res = client.post(f"/api/v1/maintenance/logs/{log['id']}/start", headers=maint_h)
    assert start_res.status_code == 200
    assert start_res.json()["status"] == "IN_PROGRESS"

    m_during = client.get(f"/api/v1/maintenance/machines/{machine['id']}", headers=maint_h).json()
    assert m_during["status"] == "UNDER_MAINTENANCE"

    # 4. Complete maintenance -> Machine returns to OPERATIONAL
    next_due = date.today() + timedelta(days=90)
    comp_res = client.post(
        f"/api/v1/maintenance/logs/{log['id']}/complete",
        headers=maint_h,
        json={
            "downtime_hours": "2.50",
            "cost": "350.00",
            "resolution_notes": "Bearings lubricated and alignment verified",
            "next_maintenance_date": str(next_due),
        },
    )
    assert comp_res.status_code == 200
    assert comp_res.json()["status"] == "COMPLETED"
    assert Decimal(comp_res.json()["downtime_hours"]) == Decimal("2.50")
    assert Decimal(comp_res.json()["cost"]) == Decimal("350.00")

    m_after = client.get(f"/api/v1/maintenance/machines/{machine['id']}", headers=maint_h).json()
    assert m_after["status"] == "OPERATIONAL"
    assert m_after["last_maintenance_date"] == str(date.today())
    assert m_after["next_maintenance_date"] == str(next_due)


def test_live_dashboard_analytics_and_operational_reports(
    client: TestClient,
    user_factory,
    auth_headers_for,
) -> None:
    """Dashboard and Reports return live DB-computed KPIs with zero hardcoded values."""
    admin = user_factory(
        email="admin@smartfactory.com",
        username="sysadmin",
        role_name=RoleName.ADMIN,
    )
    inv = user_factory(
        email="inv@smartfactory.com",
        username="invmgr",
        role_name=RoleName.INVENTORY_MANAGER,
    )
    h = auth_headers_for(admin)

    # 1. Verify empty database returns zeros cleanly (no hardcoded values)
    empty_dash = client.get("/api/v1/dashboard/summary", headers=h)
    assert empty_dash.status_code == 200
    e = empty_dash.json()
    assert e["inventory"]["total_raw_materials"] == 0
    assert Decimal(e["inventory"]["raw_material_inventory_value"]) == Decimal("0.0000")
    assert e["production_quality"]["quality_pass_rate_pct"] == 0.0
    assert e["maintenance"]["total_active_machines"] == 0

    # 2. Populate end-to-end ERP operational data
    sup = client.post(
        "/api/v1/suppliers",
        headers=h,
        json={"code": "SUP-RPT-1", "name": "Nordic Steel"},
    ).json()
    rm = client.post(
        "/api/v1/inventory/raw-materials",
        headers=h,
        json={
            "sku": "RM-RPT-1",
            "name": "Steel Billet",
            "reorder_level": "15",
            "unit_cost": "10.00",
            "initial_stock": "0",
        },
    ).json()
    fg = client.post(
        "/api/v1/inventory/products",
        headers=h,
        json={
            "sku": "FG-RPT-1",
            "name": "Valve Housing",
            "minimum_stock_level": "5",
            "standard_cost": "40.00",
        },
    ).json()

    # PO + Approve + Receive 20 units @ 10.00 = 200.00 value
    po = client.post(
        "/api/v1/purchase-orders",
        headers=h,
        json={
            "supplier_id": sup["id"],
            "items": [{"raw_material_id": rm["id"], "quantity_ordered": "20", "unit_price": "10.00"}],
        },
    ).json()
    client.post(f"/api/v1/purchase-orders/{po['id']}/approve", headers=h)
    po_item_id = po["items"][0]["id"]
    client.post(
        "/api/v1/goods-receipts",
        headers=h,
        json={
            "purchase_order_id": po["id"],
            "items": [{"purchase_order_item_id": po_item_id, "quantity_received": "20"}],
        },
    )

    # BOM + Production Order for 10 units (consumes 10 units -> 10 raw left = low stock!)
    bom = client.post(
        "/api/v1/boms",
        headers=h,
        json={
            "product_id": fg["id"],
            "name": "Valve BOM",
            "items": [{"raw_material_id": rm["id"], "quantity_per_unit": "1"}],
        },
    ).json()
    wo = client.post(
        "/api/v1/production-orders",
        headers=h,
        json={"product_id": fg["id"], "bom_id": bom["id"], "quantity_planned": "10"},
    ).json()
    client.post(f"/api/v1/production-orders/{wo['id']}/start", headers=h)
    client.post(f"/api/v1/production-orders/{wo['id']}/consume-materials", headers=h)
    client.post(
        f"/api/v1/production-orders/{wo['id']}/complete",
        headers=h,
        json={"quantity_produced": "10"},
    )

    # QC Inspection: 8 passed, 2 failed -> 80% pass rate, FG stock = 8 * 40.00 = 320.00
    client.post(
        "/api/v1/quality-inspections",
        headers=h,
        json={
            "production_order_id": wo["id"],
            "quantity_inspected": "10",
            "quantity_passed": "8",
            "quantity_failed": "2",
            "quantity_scrapped": "0",
        },
    )

    # Machine + completed breakdown log (4.00h, 500.00) + overdue scheduled log
    machine = client.post(
        "/api/v1/maintenance/machines",
        headers=h,
        json={"machine_code": "MCH-PRESS-1", "name": "Hydraulic Press", "machine_type": "Press"},
    ).json()
    log1 = client.post(
        "/api/v1/maintenance/logs",
        headers=h,
        json={
            "machine_id": machine["id"],
            "maintenance_type": "BREAKDOWN",
            "priority": "CRITICAL",
            "title": "Seal leak repair",
        },
    ).json()
    client.post(f"/api/v1/maintenance/logs/{log1['id']}/start", headers=h)
    client.post(
        f"/api/v1/maintenance/logs/{log1['id']}/complete",
        headers=h,
        json={"downtime_hours": "4.00", "cost": "500.00", "resolution_notes": "Replaced main seal"},
    )
    # Overdue scheduled maintenance log
    client.post(
        "/api/v1/maintenance/logs",
        headers=h,
        json={
            "machine_id": machine["id"],
            "maintenance_type": "PREVENTIVE",
            "priority": "MEDIUM",
            "title": "Filter inspection",
            "scheduled_date": str(date.today() - timedelta(days=2)),
        },
    )

    # 3. Verify live Dashboard KPIs
    dash = client.get("/api/v1/dashboard/summary", headers=h).json()
    assert dash["inventory"]["total_raw_materials"] == 1
    assert dash["inventory"]["low_stock_raw_materials"] == 1  # 10 <= 15 reorder level
    assert Decimal(dash["inventory"]["raw_material_inventory_value"]) == Decimal("100.0000")
    assert dash["inventory"]["total_products"] == 1
    assert dash["inventory"]["low_stock_products"] == 0  # 8 > 5 min level
    assert Decimal(dash["inventory"]["finished_goods_inventory_value"]) == Decimal("320.0000")

    assert dash["procurement"]["total_active_suppliers"] == 1
    assert dash["procurement"]["purchase_orders_by_status"]["RECEIVED"] == 1
    assert dash["procurement"]["open_purchase_orders_count"] == 0

    assert dash["production_quality"]["production_orders_by_status"]["COMPLETED"] == 1
    assert Decimal(dash["production_quality"]["total_units_produced"]) == Decimal("10.0000")
    assert Decimal(dash["production_quality"]["total_units_passed"]) == Decimal("8.0000")
    assert dash["production_quality"]["quality_pass_rate_pct"] == 80.0
    assert dash["production_quality"]["production_yield_pct"] == 100.0

    assert dash["maintenance"]["total_active_machines"] == 1
    assert dash["maintenance"]["machines_by_status"]["OPERATIONAL"] == 1
    assert dash["maintenance"]["open_maintenance_logs"] == 1
    assert dash["maintenance"]["overdue_maintenance_count"] == 1
    assert Decimal(dash["maintenance"]["total_downtime_hours"]) == Decimal("4.00")
    assert Decimal(dash["maintenance"]["total_maintenance_cost"]) == Decimal("500.00")

    # 4. Verify all 5 operational reports
    val_rpt = client.get("/api/v1/reports/inventory-valuation", headers=h).json()
    assert Decimal(val_rpt["grand_total_value"]) == Decimal("420.0000")
    assert len(val_rpt["items"]) == 2

    proc_rpt = client.get("/api/v1/reports/procurement", headers=h).json()
    assert Decimal(proc_rpt["total_spend"]) == Decimal("200.0000")
    assert proc_rpt["suppliers"][0]["received_orders"] == 1

    yield_rpt = client.get("/api/v1/reports/production-yield", headers=h).json()
    assert yield_rpt["rows"][0]["pass_rate_pct"] == 80.0

    qc_rpt = client.get("/api/v1/reports/quality-summary", headers=h).json()
    assert qc_rpt["total_inspections"] == 1
    assert qc_rpt["overall_pass_rate_pct"] == 80.0

    maint_rpt = client.get("/api/v1/reports/maintenance-history", headers=h).json()
    assert Decimal(maint_rpt["total_downtime_hours"]) == Decimal("4.00")
    assert Decimal(maint_rpt["total_maintenance_cost"]) == Decimal("500.00")
    assert maint_rpt["rows"][0]["breakdown_logs"] == 1

    # Report RBAC check: Inventory Manager can access procurement/inventory reports, not maintenance report
    assert client.get("/api/v1/reports/procurement", headers=auth_headers_for(inv)).status_code == 200
    assert client.get("/api/v1/reports/maintenance-history", headers=auth_headers_for(inv)).status_code == 403
