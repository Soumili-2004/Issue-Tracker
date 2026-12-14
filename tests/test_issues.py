"""Issues CRUD, authorization, and search/filter/sort/pagination tests."""

from fastapi.testclient import TestClient


def test_issue_crud_and_permissions(
    client: TestClient,
    admin_user: tuple[dict, dict[str, str]],
    member_user: tuple[dict, dict[str, str]],
    second_member: tuple[dict, dict[str, str]],
    sample_project: dict,
) -> None:
    _, admin_headers = admin_user
    bob, bob_headers = member_user
    _, carol_headers = second_member

    # Bob creates an issue
    create_resp = client.post(
        "/api/v1/issues",
        json={
            "project_id": sample_project["id"],
            "title": "Fix login timeout",
            "description": "Session expires prematurely",
            "type": "Bug",
            "priority": "Critical",
            "assignee_id": bob["id"],
            "due_date": "2026-12-31",
        },
        headers=bob_headers,
    )
    assert create_resp.status_code == 201
    issue = create_resp.json()
    assert issue["issue_key"] == "MIT-1"
    assert issue["status"] == "To Do"
    assert issue["reporter_id"] == bob["id"]

    # Non-reporter Member (Carol) cannot delete Bob's issue -> 403
    carol_del = client.delete(f"/api/v1/issues/{issue['id']}", headers=carol_headers)
    assert carol_del.status_code == 403

    # Reporter (Bob) can update title and priority
    upd = client.patch(
        f"/api/v1/issues/{issue['id']}",
        json={"title": "Fix login timeout on Safari", "priority": "High"},
        headers=bob_headers,
    )
    assert upd.status_code == 200
    assert upd.json()["priority"] == "High"

    # Admin can delete any issue
    admin_del = client.delete(f"/api/v1/issues/{issue['id']}", headers=admin_headers)
    assert admin_del.status_code == 204
    assert client.get(f"/api/v1/issues/{issue['id']}", headers=admin_headers).status_code == 404


def test_issue_creation_validation_errors(
    client: TestClient,
    member_user: tuple[dict, dict[str, str]],
    sample_project: dict,
) -> None:
    _, headers = member_user

    missing_proj = client.post(
        "/api/v1/issues",
        json={"project_id": 999, "title": "Orphan issue"},
        headers=headers,
    )
    assert missing_proj.status_code == 404

    missing_assignee = client.post(
        "/api/v1/issues",
        json={"project_id": sample_project["id"], "title": "Bad assignee", "assignee_id": 999},
        headers=headers,
    )
    assert missing_assignee.status_code == 404

    invalid_priority = client.post(
        "/api/v1/issues",
        json={"project_id": sample_project["id"], "title": "Bad prio", "priority": "Urgent"},
        headers=headers,
    )
    assert invalid_priority.status_code == 422


def test_search_filter_sort_and_pagination(
    client: TestClient,
    admin_user: tuple[dict, dict[str, str]],
    member_user: tuple[dict, dict[str, str]],
    sample_project: dict,
) -> None:
    admin, admin_headers = admin_user
    bob, _ = member_user

    payloads = [
        {
            "project_id": sample_project["id"],
            "title": "Database index tuning",
            "type": "Task",
            "priority": "Low",
            "assignee_id": admin["id"],
            "due_date": "2026-12-10",
        },
        {
            "project_id": sample_project["id"],
            "title": "Fix payment crash",
            "description": "Null pointer on checkout",
            "type": "Bug",
            "priority": "Critical",
            "assignee_id": bob["id"],
            "due_date": "2026-12-15",
        },
        {
            "project_id": sample_project["id"],
            "title": "Build export CSV story",
            "type": "Story",
            "priority": "High",
            "assignee_id": bob["id"],
            "due_date": "2026-12-25",
        },
    ]
    created_ids = []
    for p in payloads:
        resp = client.post("/api/v1/issues", json=p, headers=admin_headers)
        assert resp.status_code == 201
        created_ids.append(resp.json()["id"])

    # Move issue 2 to In Progress so status filter works
    client.patch(
        f"/api/v1/issues/{created_ids[1]}/status",
        json={"status": "In Progress"},
        headers=admin_headers,
    )

    # Search by keyword q
    search_resp = client.get("/api/v1/issues?q=payment", headers=admin_headers)
    assert search_resp.status_code == 200
    assert search_resp.json()["total"] == 1
    assert search_resp.json()["items"][0]["title"] == "Fix payment crash"

    # Filter by status + assignee + due_before
    filtered = client.get(
        f"/api/v1/issues?status=In%20Progress&assignee_id={bob['id']}&due_before=2026-12-20",
        headers=admin_headers,
    )
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1

    # Filter by type
    bugs = client.get("/api/v1/issues?type=Bug", headers=admin_headers)
    assert bugs.json()["total"] == 1

    # Pagination & sorting by due_date ascending
    page1 = client.get(
        "/api/v1/issues?sort_by=due_date&sort_order=asc&page=1&page_size=2",
        headers=admin_headers,
    )
    assert page1.status_code == 200
    data1 = page1.json()
    assert data1["total"] == 3
    assert data1["total_pages"] == 2
    assert len(data1["items"]) == 2
    assert data1["items"][0]["due_date"] == "2026-12-10"

    page2 = client.get(
        "/api/v1/issues?sort_by=due_date&sort_order=asc&page=2&page_size=2",
        headers=admin_headers,
    )
    assert len(page2.json()["items"]) == 1
    assert page2.json()["items"][0]["due_date"] == "2026-12-25"
