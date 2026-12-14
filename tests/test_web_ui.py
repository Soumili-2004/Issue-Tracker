"""Jinja2 server-rendered web UI integration tests."""

from fastapi.testclient import TestClient


def test_health_and_unauthenticated_redirect(client: TestClient) -> None:
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}

    root = client.get("/", follow_redirects=False)
    assert root.status_code == 303
    assert root.headers["location"] == "/login"


def test_web_ui_end_to_end_flow(client: TestClient) -> None:
    # Register via HTML form (sets cookie and redirects to /dashboard)
    reg = client.post(
        "/register",
        data={
            "username": "webuser",
            "email": "web@example.com",
            "full_name": "Web User",
            "password": "Password123",
        },
        follow_redirects=False,
    )
    assert reg.status_code == 303
    assert reg.headers["location"] == "/dashboard"

    # Dashboard renders
    dash = client.get("/dashboard")
    assert dash.status_code == 200
    assert "Team Dashboard" in dash.text

    # Create project via HTML form
    proj = client.post(
        "/projects",
        data={"key": "UI", "name": "UI Project", "description": "Web UI test"},
        follow_redirects=True,
    )
    assert proj.status_code == 200
    assert "UI Project" in proj.text

    # Create issue via HTML form
    issue = client.post(
        "/issues",
        data={
            "project_id": "1",
            "title": "Render issue detail page",
            "description": "Check comments and workflow buttons",
            "type": "Story",
            "priority": "High",
            "assignee_id": "",
            "due_date": "",
        },
        follow_redirects=True,
    )
    assert issue.status_code == 200
    assert "UI-1" in issue.text
    assert "Move to In Progress" in issue.text

    # Invalid workflow transition via UI renders error banner (400)
    bad_status = client.post(
        "/issues/1/status",
        data={"status": "Done"},
    )
    assert bad_status.status_code == 400
    assert "Cannot transition issue" in bad_status.text

    # Valid transition + comment via UI
    ok_status = client.post(
        "/issues/1/status",
        data={"status": "In Progress"},
        follow_redirects=True,
    )
    assert ok_status.status_code == 200
    assert "In Progress" in ok_status.text

    comment = client.post(
        "/issues/1/comments",
        data={"body": "Looks good from UI!"},
        follow_redirects=True,
    )
    assert comment.status_code == 200
    assert "Looks good from UI!" in comment.text

    # Logout clears session
    logout = client.post("/logout", follow_redirects=False)
    assert logout.status_code == 303
    assert client.get("/dashboard", follow_redirects=False).status_code == 303
