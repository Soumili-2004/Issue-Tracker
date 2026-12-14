"""Status workflow rules, comments, and activity log tests."""

from fastapi.testclient import TestClient


def test_status_workflow_transitions(
    client: TestClient,
    admin_user: tuple[dict, dict[str, str]],
    sample_project: dict,
) -> None:
    _, headers = admin_user
    resp = client.post(
        "/api/v1/issues",
        json={"project_id": sample_project["id"], "title": "Workflow check"},
        headers=headers,
    )
    issue_id = resp.json()["id"]

    # Invalid: To Do -> Done
    bad1 = client.patch(
        f"/api/v1/issues/{issue_id}/status",
        json={"status": "Done"},
        headers=headers,
    )
    assert bad1.status_code == 400
    assert bad1.json()["error_code"] == "INVALID_STATUS_TRANSITION"

    # Invalid: To Do -> In Review via PATCH /issues/{id}
    bad2 = client.patch(
        f"/api/v1/issues/{issue_id}",
        json={"status": "In Review"},
        headers=headers,
    )
    assert bad2.status_code == 400

    # Valid chain: To Do -> In Progress -> In Review -> Done
    for next_status in ("In Progress", "In Review", "Done"):
        ok = client.patch(
            f"/api/v1/issues/{issue_id}/status",
            json={"status": next_status},
            headers=headers,
        )
        assert ok.status_code == 200
        assert ok.json()["status"] == next_status

    # Invalid reopen: Done -> To Do
    bad_reopen = client.patch(
        f"/api/v1/issues/{issue_id}/status",
        json={"status": "To Do"},
        headers=headers,
    )
    assert bad_reopen.status_code == 400

    # Valid reopen: Done -> In Progress
    reopen = client.patch(
        f"/api/v1/issues/{issue_id}/status",
        json={"status": "In Progress"},
        headers=headers,
    )
    assert reopen.status_code == 200
    assert reopen.json()["status"] == "In Progress"


def test_comments_and_activity_log(
    client: TestClient,
    admin_user: tuple[dict, dict[str, str]],
    member_user: tuple[dict, dict[str, str]],
    second_member: tuple[dict, dict[str, str]],
    sample_project: dict,
) -> None:
    _, admin_headers = admin_user
    _, bob_headers = member_user
    _, carol_headers = second_member

    issue_resp = client.post(
        "/api/v1/issues",
        json={"project_id": sample_project["id"], "title": "Audit log target"},
        headers=bob_headers,
    )
    issue_id = issue_resp.json()["id"]

    # Update priority and status
    client.patch(
        f"/api/v1/issues/{issue_id}",
        json={"priority": "High", "status": "In Progress"},
        headers=bob_headers,
    )

    # Bob adds a comment
    comment_resp = client.post(
        f"/api/v1/issues/{issue_id}/comments",
        json={"body": "Investigating root cause now."},
        headers=bob_headers,
    )
    assert comment_resp.status_code == 201
    comment_id = comment_resp.json()["id"]

    # List comments
    comments = client.get(f"/api/v1/issues/{issue_id}/comments", headers=carol_headers)
    assert comments.status_code == 200
    assert len(comments.json()) == 1

    # Carol (non-author Member) cannot delete Bob's comment -> 403
    forbidden = client.delete(f"/api/v1/comments/{comment_id}", headers=carol_headers)
    assert forbidden.status_code == 403

    # Admin can delete comment -> 204
    deleted = client.delete(f"/api/v1/comments/{comment_id}", headers=admin_headers)
    assert deleted.status_code == 204

    # Verify activity log recorded created, priority updated, status_changed, and comment_added
    act_resp = client.get(f"/api/v1/issues/{issue_id}/activities", headers=bob_headers)
    assert act_resp.status_code == 200
    activities = act_resp.json()
    actions = [a["action"] for a in activities]
    assert actions == ["created", "updated", "status_changed", "comment_added"]
    assert activities[1]["field_name"] == "priority"
    assert activities[1]["old_value"] == "Medium"
    assert activities[1]["new_value"] == "High"
    assert activities[2]["old_value"] == "To Do"
    assert activities[2]["new_value"] == "In Progress"
