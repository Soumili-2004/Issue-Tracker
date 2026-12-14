# Phase 6: Test Case Document

This document catalogs functional, edge-case, and failure test scenarios verified by the automated `pytest` suite (`tests/`).

## Test Scenarios Matrix

| ID | Category | Scenario | Input | Expected Result |
| :--- | :--- | :--- | :--- | :--- |
| **TC-01** | Auth | First user bootstrap Admin | `POST /api/v1/auth/register` on empty DB | `201 Created`; returned user has `role = "Admin"` and no `hashed_password` exposed. |
| **TC-02** | Auth | Subsequent user defaults to Member | `POST /api/v1/auth/register` when users exist | `201 Created`; returned user has `role = "Member"`. |
| **TC-03** | Auth | Duplicate username or email | Register with existing `username` or `email` | `409 Conflict` with `error_code = "CONFLICT"`. |
| **TC-04** | Auth | Weak password rejected | Register with 4-char password | `422 Unprocessable Content` (`VALIDATION_ERROR`). |
| **TC-05** | Auth | Login with username, email, or OAuth2 form | `POST /api/v1/auth/login` or `/token` with valid credentials | `200 OK` with `access_token` and `token_type = "bearer"`. |
| **TC-06** | Auth | Invalid password rejected | `POST /api/v1/auth/login` with wrong password | `401 Unauthorized` (`UNAUTHORIZED`). |
| **TC-07** | Auth | Protected endpoint without/invalid JWT | `GET /api/v1/auth/me` missing or tampered token | `401 Unauthorized`. |
| **TC-08** | RBAC | Member attempts role escalation | `PATCH /api/v1/users/{id}/role` as Member | `403 Forbidden` (`FORBIDDEN`). |
| **TC-09** | RBAC | Admin promotes Member | `PATCH /api/v1/users/{id}/role` as Admin | `200 OK`; user role updated to `Admin`. |
| **TC-10** | Projects | Create project & key normalization | `POST /api/v1/projects` with `key = "web"` | `201 Created`; `key` normalized to `"WEB"`. |
| **TC-11** | Projects | Duplicate project key | `POST /api/v1/projects` with existing key | `409 Conflict`. |
| **TC-12** | Projects | Member attempts project deletion | `DELETE /api/v1/projects/{id}` as Member | `403 Forbidden`. |
| **TC-13** | Projects | Admin deletes project | `DELETE /api/v1/projects/{id}` as Admin | `204 No Content`; subsequent GET returns `404 Not Found`. |
| **TC-14** | Issues | Create issue auto-generates key | `POST /api/v1/issues` on project `MIT` | `201 Created`; `issue_key = "MIT-1"`, `status = "To Do"`, `reporter_id` set from JWT. |
| **TC-15** | Issues | Invalid project or assignee ID | `POST /api/v1/issues` with `project_id = 999` or `assignee_id = 999` | `404 Not Found`. |
| **TC-16** | Issues | Non-reporter Member deletes issue | `DELETE /api/v1/issues/{id}` by another Member | `403 Forbidden`. |
| **TC-17** | Issues | Reporter or Admin deletes issue | `DELETE /api/v1/issues/{id}` by reporter or Admin | `204 No Content`. |
| **TC-18** | Workflow | Disallowed transition (`To Do` -> `Done`) | `PATCH /api/v1/issues/{id}/status` with `Done` | `400 Bad Request` (`INVALID_STATUS_TRANSITION`) listing allowed next statuses. |
| **TC-19** | Workflow | Disallowed transition via `PATCH /issues/{id}` | `PATCH /api/v1/issues/{id}` with `status = "In Review"` from `To Do` | `400 Bad Request` (`INVALID_STATUS_TRANSITION`). |
| **TC-20** | Workflow | Full valid chain & reopen | `To Do -> In Progress -> In Review -> Done -> In Progress` | All 4 transitions return `200 OK`. |
| **TC-21** | Workflow | Disallowed reopen (`Done` -> `To Do`) | `PATCH /api/v1/issues/{id}/status` from `Done` to `To Do` | `400 Bad Request` (`INVALID_STATUS_TRANSITION`). |
| **TC-22** | Comments | Add & list comments | `POST` then `GET /api/v1/issues/{id}/comments` | `201 Created` and chronological list returned. |
| **TC-23** | Comments | Non-author Member deletes comment | `DELETE /api/v1/comments/{id}` by another Member | `403 Forbidden`. |
| **TC-24** | Activity | Audit trail captures lifecycle | Create, update priority, change status, add comment | `GET /api/v1/issues/{id}/activities` returns `created`, `updated`, `status_changed`, `comment_added` with old/new values and actor. |
| **TC-25** | Search | Keyword search & multi-filter | `GET /api/v1/issues?q=payment&status=In Progress&assignee_id=...` | `200 OK` returning only matching issues. |
| **TC-26** | Search | Sorting and pagination | `GET /api/v1/issues?sort_by=due_date&sort_order=asc&page=1&page_size=2` | `200 OK` with accurate `total`, `total_pages`, and sorted slice. |
| **TC-27** | Dashboard | Status/priority counts & overdue | `GET /api/v1/dashboard` with past-due open + past-due Done issues | `overdue_issues` excludes `Done` issues; `assigned_to_me` lists current user's issues. |
| **TC-28** | Web UI | Unauthenticated redirect & login cookie flow | `GET /` -> `POST /register` -> `/dashboard` -> `/projects` -> `/issues` -> `/logout` | Redirects to `/login` when unauthenticated; cookie session works across pages; invalid status shows HTTP `400` error banner. |
