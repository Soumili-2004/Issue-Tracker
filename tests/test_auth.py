"""Authentication and RBAC tests."""

from fastapi.testclient import TestClient

from tests.conftest import register_and_login


def test_first_user_is_admin_and_second_is_member(client: TestClient) -> None:
    admin, admin_headers = register_and_login(
        client, "alice", "alice@example.com", "Alice Admin"
    )
    member, member_headers = register_and_login(
        client, "bob", "bob@example.com", "Bob Member"
    )

    assert admin["role"] == "Admin"
    assert member["role"] == "Member"
    assert "hashed_password" not in admin

    me_resp = client.get("/api/v1/auth/me", headers=member_headers)
    assert me_resp.status_code == 200
    assert me_resp.json()["username"] == "bob"

    users_resp = client.get("/api/v1/users", headers=admin_headers)
    assert users_resp.status_code == 200
    assert len(users_resp.json()) == 2


def test_duplicate_username_or_email_rejected(client: TestClient) -> None:
    register_and_login(client, "alice", "alice@example.com", "Alice")

    dup_user = client.post(
        "/api/v1/auth/register",
        json={
            "username": "alice",
            "email": "other@example.com",
            "full_name": "Other",
            "password": "Password123",
        },
    )
    assert dup_user.status_code == 409
    assert dup_user.json()["error_code"] == "CONFLICT"

    dup_email = client.post(
        "/api/v1/auth/register",
        json={
            "username": "alice2",
            "email": "alice@example.com",
            "full_name": "Other",
            "password": "Password123",
        },
    )
    assert dup_email.status_code == 409


def test_login_with_email_and_oauth2_form(client: TestClient) -> None:
    register_and_login(client, "alice", "alice@example.com", "Alice")

    email_login = client.post(
        "/api/v1/auth/login",
        json={"username": "alice@example.com", "password": "SecretPass123"},
    )
    assert email_login.status_code == 200
    assert "access_token" in email_login.json()

    form_login = client.post(
        "/api/v1/auth/token",
        data={"username": "alice", "password": "SecretPass123"},
    )
    assert form_login.status_code == 200
    assert form_login.json()["token_type"] == "bearer"


def test_invalid_credentials_and_protected_routes(client: TestClient) -> None:
    register_and_login(client, "alice", "alice@example.com", "Alice")

    bad_login = client.post(
        "/api/v1/auth/login",
        json={"username": "alice", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    no_token = client.get("/api/v1/auth/me")
    assert no_token.status_code == 401

    bad_token = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid.jwt.token"},
    )
    assert bad_token.status_code == 401


def test_role_update_admin_only(
    client: TestClient,
    admin_user: tuple[dict, dict[str, str]],
    member_user: tuple[dict, dict[str, str]],
) -> None:
    _, admin_headers = admin_user
    member, member_headers = member_user

    forbidden = client.patch(
        f"/api/v1/users/{member['id']}/role",
        json={"role": "Admin"},
        headers=member_headers,
    )
    assert forbidden.status_code == 403

    promoted = client.patch(
        f"/api/v1/users/{member['id']}/role",
        json={"role": "Admin"},
        headers=admin_headers,
    )
    assert promoted.status_code == 200
    assert promoted.json()["role"] == "Admin"

    missing = client.patch(
        "/api/v1/users/9999/role",
        json={"role": "Member"},
        headers=admin_headers,
    )
    assert missing.status_code == 404
