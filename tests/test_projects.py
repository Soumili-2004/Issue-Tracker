"""Projects CRUD and Admin-only deletion tests."""

from fastapi.testclient import TestClient


def test_projects_crud_lifecycle(
    client: TestClient,
    admin_user: tuple[dict, dict[str, str]],
    member_user: tuple[dict, dict[str, str]],
) -> None:
    _, admin_headers = admin_user
    _, member_headers = member_user

    # Member creates project with lowercase key -> normalized to uppercase
    create_resp = client.post(
        "/api/v1/projects",
        json={"key": "web", "name": "Web Portal", "description": "Customer UI"},
        headers=member_headers,
    )
    assert create_resp.status_code == 201
    project = create_resp.json()
    assert project["key"] == "WEB"

    # Duplicate key fails with 409
    dup_resp = client.post(
        "/api/v1/projects",
        json={"key": "WEB", "name": "Duplicate"},
        headers=member_headers,
    )
    assert dup_resp.status_code == 409

    # List & Get
    list_resp = client.get("/api/v1/projects", headers=member_headers)
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    get_resp = client.get(f"/api/v1/projects/{project['id']}", headers=member_headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["name"] == "Web Portal"

    # Update
    patch_resp = client.patch(
        f"/api/v1/projects/{project['id']}",
        json={"name": "Web Portal v2"},
        headers=member_headers,
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["name"] == "Web Portal v2"

    # Member cannot delete project -> 403
    member_del = client.delete(
        f"/api/v1/projects/{project['id']}", headers=member_headers
    )
    assert member_del.status_code == 403

    # Admin can delete project -> 204
    admin_del = client.delete(
        f"/api/v1/projects/{project['id']}", headers=admin_headers
    )
    assert admin_del.status_code == 204

    # Deleted project returns 404
    after_del = client.get(f"/api/v1/projects/{project['id']}", headers=admin_headers)
    assert after_del.status_code == 404


def test_project_not_found(
    client: TestClient, member_user: tuple[dict, dict[str, str]]
) -> None:
    _, headers = member_user
    assert client.get("/api/v1/projects/999", headers=headers).status_code == 404
    assert (
        client.patch(
            "/api/v1/projects/999", json={"name": "Nope"}, headers=headers
        ).status_code
        == 404
    )
