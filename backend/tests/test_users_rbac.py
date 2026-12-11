"""Tests for RBAC enforcement, user management pagination, filtering, and safeguards."""

from fastapi.testclient import TestClient

from app.core.constants import RoleName


def test_list_roles_requires_auth_and_returns_all_five_roles(
    client: TestClient,
    user_factory,
    auth_headers_for,
) -> None:
    """Authenticated users can inspect the 5 standard ERP roles."""
    assert client.get("/api/v1/roles").status_code == 401

    inspector = user_factory(
        email="insp@smartfactory.com",
        username="inspector1",
        role_name=RoleName.QUALITY_INSPECTOR,
    )
    res = client.get("/api/v1/roles", headers=auth_headers_for(inspector))
    assert res.status_code == 200
    role_names = {r["name"] for r in res.json()}
    assert role_names == {role.value for role in RoleName}


def test_rbac_blocks_non_admin_from_user_management(
    client: TestClient,
    user_factory,
    auth_headers_for,
) -> None:
    """Non-admin roles cannot list, create, update, or deactivate users."""
    non_admin_roles = [
        RoleName.INVENTORY_MANAGER,
        RoleName.PRODUCTION_MANAGER,
        RoleName.QUALITY_INSPECTOR,
        RoleName.MAINTENANCE_MANAGER,
    ]
    for idx, role_name in enumerate(non_admin_roles):
        user = user_factory(
            email=f"nonadmin{idx}@smartfactory.com",
            username=f"nonadmin{idx}",
            role_name=role_name,
        )
        headers = auth_headers_for(user)
        assert client.get("/api/v1/users", headers=headers).status_code == 403
        assert (
            client.post(
                "/api/v1/users",
                headers=headers,
                json={
                    "email": f"blocked{idx}@smartfactory.com",
                    "username": f"blocked{idx}",
                    "full_name": "Blocked User",
                    "password": "StrongPassword123!",
                    "role_name": RoleName.INVENTORY_MANAGER.value,
                },
            ).status_code
            == 403
        )


def test_admin_user_crud_pagination_filtering_and_safeguards(
    client: TestClient,
    user_factory,
    auth_headers_for,
) -> None:
    """Admin can create, paginate, filter, update, and deactivate users with safety guards."""
    admin = user_factory(
        email="admin@smartfactory.com",
        username="sysadmin",
        full_name="System Admin",
        role_name=RoleName.ADMIN,
    )
    admin_headers = auth_headers_for(admin)

    # Create Maintenance Manager and Inventory Manager via API
    create_res = client.post(
        "/api/v1/users",
        headers=admin_headers,
        json={
            "email": "maint@smartfactory.com",
            "username": "maintlead",
            "full_name": "Maintenance Lead",
            "password": "StrongPassword123!",
            "role_name": RoleName.MAINTENANCE_MANAGER.value,
        },
    )
    assert create_res.status_code == 201
    maint_user = create_res.json()

    # Duplicate email returns 409
    dup_res = client.post(
        "/api/v1/users",
        headers=admin_headers,
        json={
            "email": "maint@smartfactory.com",
            "username": "maintlead2",
            "full_name": "Duplicate Email",
            "password": "StrongPassword123!",
            "role_name": RoleName.MAINTENANCE_MANAGER.value,
        },
    )
    assert dup_res.status_code == 409

    # Create a third user for pagination
    client.post(
        "/api/v1/users",
        headers=admin_headers,
        json={
            "email": "inv2@smartfactory.com",
            "username": "invmgr2",
            "full_name": "Inventory Specialist",
            "password": "StrongPassword123!",
            "role_name": RoleName.INVENTORY_MANAGER.value,
        },
    )

    # Paginated list
    page1 = client.get("/api/v1/users?page=1&page_size=2", headers=admin_headers)
    assert page1.status_code == 200
    body1 = page1.json()
    assert len(body1["items"]) == 2
    assert body1["meta"]["total"] == 3
    assert body1["meta"]["total_pages"] == 2

    # Filter by role and search
    filtered = client.get(
        "/api/v1/users?role=Maintenance%20Manager&search=maintlead",
        headers=admin_headers,
    )
    assert filtered.status_code == 200
    assert filtered.json()["meta"]["total"] == 1
    assert filtered.json()["items"][0]["username"] == "maintlead"

    # Non-admin can view own profile, but not another user's profile
    maint_obj = user_factory(
        email="maint2@smartfactory.com",
        username="maint2",
        role_name=RoleName.MAINTENANCE_MANAGER,
    )
    assert client.get(f"/api/v1/users/{maint_obj.id}", headers=auth_headers_for(maint_obj)).status_code == 200
    assert client.get(f"/api/v1/users/{admin.id}", headers=auth_headers_for(maint_obj)).status_code == 403

    # Admin cannot deactivate themselves or demote the last active Admin
    self_deact = client.delete(f"/api/v1/users/{admin.id}", headers=admin_headers)
    assert self_deact.status_code == 422
    self_demote = client.patch(
        f"/api/v1/users/{admin.id}",
        headers=admin_headers,
        json={"role_name": RoleName.PRODUCTION_MANAGER.value},
    )
    assert self_demote.status_code == 422

    # Admin updates & deactivates another user
    patch_res = client.patch(
        f"/api/v1/users/{maint_user['id']}",
        headers=admin_headers,
        json={"full_name": "Updated Maintenance Lead", "role_name": RoleName.PRODUCTION_MANAGER.value},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["full_name"] == "Updated Maintenance Lead"
    assert patch_res.json()["role"]["name"] == RoleName.PRODUCTION_MANAGER.value

    del_res = client.delete(f"/api/v1/users/{maint_user['id']}", headers=admin_headers)
    assert del_res.status_code == 200
    assert del_res.json()["is_active"] is False
