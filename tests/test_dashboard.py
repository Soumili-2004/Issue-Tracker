"""Dashboard endpoint tests."""

from datetime import date, timedelta

from fastapi.testclient import TestClient


def test_dashboard_metrics_overdue_and_assigned(
    client: TestClient,
    admin_user: tuple[dict, dict[str, str]],
    member_user: tuple[dict, dict[str, str]],
    sample_project: dict,
) -> None:
    admin, admin_headers = admin_user
    bob, bob_headers = member_user

    yesterday = (date.today() - timedelta(days=1)).isoformat()
    next_week = (date.today() + timedelta(days=7)).isoformat()

    # Overdue issue assigned to Bob
    client.post(
        "/api/v1/issues",
        json={
            "project_id": sample_project["id"],
            "title": "Overdue bug",
            "priority": "Critical",
            "assignee_id": bob["id"],
            "due_date": yesterday,
        },
        headers=admin_headers,
    )

    # Done issue with past due date (should NOT be counted as overdue)
    done_issue = client.post(
        "/api/v1/issues",
        json={
            "project_id": sample_project["id"],
            "title": "Completed past issue",
            "priority": "Low",
            "assignee_id": admin["id"],
            "due_date": yesterday,
        },
        headers=admin_headers,
    ).json()
    for st in ("In Progress", "In Review", "Done"):
        client.patch(
            f"/api/v1/issues/{done_issue['id']}/status",
            json={"status": st},
            headers=admin_headers,
        )

    # Future issue assigned to Bob
    client.post(
        "/api/v1/issues",
        json={
            "project_id": sample_project["id"],
            "title": "Upcoming task",
            "priority": "Medium",
            "assignee_id": bob["id"],
            "due_date": next_week,
        },
        headers=admin_headers,
    )

    dash = client.get("/api/v1/dashboard", headers=bob_headers)
    assert dash.status_code == 200
    data = dash.json()

    assert data["total_issues"] == 3
    assert data["counts_by_status"]["To Do"] == 2
    assert data["counts_by_status"]["Done"] == 1
    assert data["counts_by_priority"]["Critical"] == 1
    assert len(data["overdue_issues"]) == 1
    assert data["overdue_issues"][0]["title"] == "Overdue bug"
    assert len(data["assigned_to_me"]) == 2
