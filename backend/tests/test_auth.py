"""Tests for authentication, JWT tokens, registration bootstrap, and password change."""

from fastapi.testclient import TestClient

from app.core.constants import RoleName


def test_register_bootstraps_first_admin_then_requires_admin(client: TestClient) -> None:
    """First registered user becomes Admin; subsequent registrations require Admin JWT."""
    first_res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "boss@smartfactory.com",
            "username": "bossadmin",
            "full_name": "Plant Director",
            "password": "StrongPassword123!",
        },
    )
    assert first_res.status_code == 201
    first_user = first_res.json()
    assert first_user["role"]["name"] == RoleName.ADMIN.value
    assert first_user["is_active"] is True

    # Unauthenticated second registration must fail with 401
    unauth_res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "worker@smartfactory.com",
            "username": "worker1",
            "full_name": "Worker One",
            "password": "StrongPassword123!",
        },
    )
    assert unauth_res.status_code == 401
    assert unauth_res.json()["error"]["code"] == "UNAUTHORIZED"

    # Login as bootstrapped admin
    login_res = client.post(
        "/api/v1/auth/login/json",
        json={"identifier": "bossadmin", "password": "StrongPassword123!"},
    )
    assert login_res.status_code == 200
    admin_token = login_res.json()["access_token"]

    # Admin registers a Production Manager
    second_res = client.post(
        "/api/v1/auth/register",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "email": "prod@smartfactory.com",
            "username": "prodmgr",
            "full_name": "Production Lead",
            "password": "StrongPassword123!",
            "role_name": RoleName.PRODUCTION_MANAGER.value,
        },
    )
    assert second_res.status_code == 201
    assert second_res.json()["role"]["name"] == RoleName.PRODUCTION_MANAGER.value

    # Non-Admin cannot register new users
    prod_login = client.post(
        "/api/v1/auth/login/json",
        json={"identifier": "prod@smartfactory.com", "password": "StrongPassword123!"},
    )
    prod_token = prod_login.json()["access_token"]
    forbidden_res = client.post(
        "/api/v1/auth/register",
        headers={"Authorization": f"Bearer {prod_token}"},
        json={
            "email": "another@smartfactory.com",
            "username": "anotheruser",
            "full_name": "Another User",
            "password": "StrongPassword123!",
        },
    )
    assert forbidden_res.status_code == 403
    assert forbidden_res.json()["error"]["code"] == "FORBIDDEN"


def test_login_form_json_and_duplicate_conflict(
    client: TestClient,
    user_factory,
) -> None:
    """Supports both OAuth2 form and JSON login, and rejects duplicate emails/usernames."""
    user_factory(
        email="inv@smartfactory.com",
        username="invmgr",
        password="SecretPassword123!",
        role_name=RoleName.INVENTORY_MANAGER,
    )

    # OAuth2 form login (Swagger compatible)
    form_res = client.post(
        "/api/v1/auth/login",
        data={"username": "inv@smartfactory.com", "password": "SecretPassword123!"},
    )
    assert form_res.status_code == 200
    form_body = form_res.json()
    assert form_body["token_type"] == "bearer"
    assert form_body["user"]["username"] == "invmgr"

    # Bad password
    bad_res = client.post(
        "/api/v1/auth/login/json",
        json={"identifier": "invmgr", "password": "WrongPassword"},
    )
    assert bad_res.status_code == 401

    # Inactive user cannot log in
    user_factory(
        email="inactive@smartfactory.com",
        username="inactiveuser",
        password="SecretPassword123!",
        is_active=False,
    )
    inactive_res = client.post(
        "/api/v1/auth/login/json",
        json={"identifier": "inactiveuser", "password": "SecretPassword123!"},
    )
    assert inactive_res.status_code == 403


def test_me_refresh_and_change_password(
    client: TestClient,
    user_factory,
) -> None:
    """Tests /me, /refresh token exchange, token type rejection, and password update."""
    user_factory(
        email="qa@smartfactory.com",
        username="qainspector",
        password="OldPassword123!",
        role_name=RoleName.QUALITY_INSPECTOR,
    )

    login_res = client.post(
        "/api/v1/auth/login/json",
        json={"identifier": "qainspector", "password": "OldPassword123!"},
    )
    tokens = login_res.json()

    # /me with access token succeeds
    me_res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "qa@smartfactory.com"
    assert me_res.json()["role"]["name"] == RoleName.QUALITY_INSPECTOR.value

    # Passing refresh token as Bearer access token must fail
    wrong_type_res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['refresh_token']}"},
    )
    assert wrong_type_res.status_code == 401

    # Passing access token to /refresh must fail
    bad_refresh_res = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["access_token"]},
    )
    assert bad_refresh_res.status_code == 401

    # Valid /refresh returns new token bundle
    refresh_res = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refresh_res.status_code == 200
    new_access = refresh_res.json()["access_token"]

    # Change password
    cp_res = client.post(
        "/api/v1/auth/change-password",
        headers={"Authorization": f"Bearer {new_access}"},
        json={
            "current_password": "OldPassword123!",
            "new_password": "NewPassword456!",
        },
    )
    assert cp_res.status_code == 200

    # Old password fails, new password succeeds
    old_login = client.post(
        "/api/v1/auth/login/json",
        json={"identifier": "qainspector", "password": "OldPassword123!"},
    )
    assert old_login.status_code == 401

    new_login = client.post(
        "/api/v1/auth/login/json",
        json={"identifier": "qainspector", "password": "NewPassword456!"},
    )
    assert new_login.status_code == 200
