# Phase 1: Requirements & Agile Planning

## 1. Project Overview
**Mini Issue Tracker** is a lightweight Jira-style issue tracking web application designed for small software teams to organize projects, track bugs/tasks/stories, enforce workflow transitions, collaborate via comments, inspect audit history, and monitor progress from a centralized dashboard.

---

## 2. User Roles & Permissions
| Role | Capabilities |
| :--- | :--- |
| **Admin** | All Member capabilities, plus: delete any project, delete any issue or comment, update user roles (`Admin` / `Member`). |
| **Member** | Register/login, view projects, create/update projects, create/view/update issues, delete issues they reported, add comments, delete own comments, view dashboard & activity logs. |

---

## 3. Functional Requirements (User Stories & Acceptance Criteria)

### US-01: User Registration & Authentication
**As a** team member, **I want to** register an account and log in with JWT authentication **so that** my work is attributed to me and protected from unauthorized access.
- **Acceptance Criteria:**
  - `POST /api/v1/auth/register` validates unique `username` and `email`, hashes password with `bcrypt`, and returns user info (`201 Created`).
  - Passwords are never stored or returned in plain text.
  - The first user registered in an empty database is assigned `Admin`; all subsequent public registrations default to `Member` to prevent privilege escalation.
  - `POST /api/v1/auth/login` (and `/api/v1/auth/token` for OAuth2 form clients) verifies credentials and returns a signed JWT access token (`200 OK`) or `401 Unauthorized` on invalid credentials.
  - Protected routes reject missing/expired/invalid tokens with `401 Unauthorized`.

### US-02: Project Management (CRUD)
**As a** team member, **I want to** create, view, and update projects, and as an Admin delete obsolete projects **so that** issues are organized by product or module.
- **Acceptance Criteria:**
  - `POST /api/v1/projects` creates a project with unique uppercase `key` (2–10 alphanumeric chars), `name`, and optional `description` (`201 Created`).
  - Duplicate project keys return `409 Conflict`.
  - `GET /api/v1/projects` and `GET /api/v1/projects/{id}` return project details (`200 OK` or `404 Not Found`).
  - `PATCH /api/v1/projects/{id}` updates name/description.
  - `DELETE /api/v1/projects/{id}` is restricted to `Admin` (`403 Forbidden` for `Member`); deleting a project cascades to its issues.

### US-03: Issue Management (CRUD)
**As a** developer or QA engineer, **I want to** log Bugs, Tasks, and Stories with priority, assignee, and due date **so that** team work is tracked clearly.
- **Acceptance Criteria:**
  - `POST /api/v1/issues` creates an issue under an existing project with auto-generated `issue_key` (e.g., `MIT-1`), initial status `To Do`, and `reporter_id` set from the authenticated user.
  - Allowed `type`: `Bug`, `Task`, `Story`. Allowed `priority`: `Low`, `Medium`, `High`, `Critical`.
  - Invalid `project_id` or `assignee_id` returns `404 Not Found`.
  - `GET /api/v1/issues/{id}` returns full issue details including reporter and assignee summaries.
  - `PATCH /api/v1/issues/{id}` updates editable fields; `DELETE /api/v1/issues/{id}` is allowed for the issue's reporter or an `Admin` (`403 Forbidden` otherwise).

### US-04: Status Workflow Enforcement
**As a** team lead, **I want** strict status transition rules enforced by the backend **so that** issues cannot skip review or be reopened inconsistently.
- **Acceptance Criteria:**
  - Allowed statuses: `To Do`, `In Progress`, `In Review`, `Done`.
  - Allowed transitions:
    - `To Do` -> `In Progress`
    - `In Progress` -> `To Do`, `In Review`
    - `In Review` -> `In Progress`, `Done`
    - `Done` -> `In Progress` (reopening a `Done` issue is allowed **only** to `In Progress`)
  - Disallowed transitions (e.g., `To Do` -> `Done`, `Done` -> `To Do`) return `400 Bad Request` with a descriptive message listing valid next statuses.
  - Both `PATCH /api/v1/issues/{id}/status` and `PATCH /api/v1/issues/{id}` enforce these rules identically.

### US-05: Issue Comments
**As a** team member, **I want to** add and view comments on issues **so that** discussions stay linked to the task.
- **Acceptance Criteria:**
  - `POST /api/v1/issues/{id}/comments` adds a non-empty comment attributed to the current user (`201 Created`).
  - `GET /api/v1/issues/{id}/comments` lists comments chronologically.
  - `DELETE /api/v1/comments/{comment_id}` is allowed only for the comment author or an `Admin` (`403 Forbidden` otherwise).

### US-06: Search, Filter, Sort & Pagination
**As a** user, **I want to** search and filter issues by status, priority, assignee, type, and due date, and sort/paginate results **so that** I can quickly find relevant work.
- **Acceptance Criteria:**
  - `GET /api/v1/issues` supports query parameters: `q` (matches title/description/issue_key), `project_id`, `status`, `priority`, `type`, `assignee_id`, `due_date`, `due_before`, `due_after`, `sort_by`, `sort_order`, `page`, `page_size`.
  - Response returns `{ items, total, page, page_size, total_pages }`.

### US-07: Activity Log (Audit Trail)
**As a** manager or teammate, **I want to** see who changed what on an issue and when **so that** changes are transparent and auditable.
- **Acceptance Criteria:**
  - Creating an issue logs a `created` activity entry.
  - Updating any tracked field (`title`, `description`, `type`, `priority`, `status`, `assignee_id`, `due_date`) records an entry with `actor_id`, `field_name`, `old_value`, `new_value`, and `created_at`.
  - Adding a comment records a `comment_added` entry.
  - `GET /api/v1/issues/{id}/activities` returns the chronological audit log.

### US-08: Team Dashboard
**As a** user, **I want** a dashboard showing issue counts by status and priority, overdue issues, and issues assigned to me **so that** I can prioritize my day immediately.
- **Acceptance Criteria:**
  - `GET /api/v1/dashboard` returns `counts_by_status`, `counts_by_priority`, `total_issues`, `overdue_issues` (`due_date < today` and `status != Done`), and `assigned_to_me`.

### US-09: Server-Rendered Web UI
**As a** team member, **I want** a clean browser UI built with Jinja2 and CSS **so that** I can use the tracker visually without API tools.
- **Acceptance Criteria:**
  - Pages for Login, Register, Dashboard, Projects, Issues List (with filters), and Issue Detail (edit, status transition, comments, activity log).
  - Uses HTTP-only JWT cookie for browser sessions and minimal CSS without heavy JS frameworks.

### US-10: Observability, Security & Portability
- Input validation errors return `422` and business/domain errors return consistent JSON error shapes (`error_code`, `detail`).
- Structured logging records request method, path, status code, and duration.
- Database connection is configured via `DATABASE_URL` environment variable so PostgreSQL can replace SQLite with no code changes.

---

## 4. Assumptions & Scope Boundaries

### Assumptions
1. **Bootstrap Admin:** When the database has zero users, the first registered user is automatically assigned `Admin` so the system can be administered immediately without hardcoded default passwords. Subsequent public registrations create `Member` accounts. Admins can promote/demote users via `/api/v1/users/{id}/role`.
2. **Team Visibility:** All authenticated users in the workspace belong to one small team and can view all projects and issues. Write restrictions apply to destructive operations (`Admin`-only project deletion; reporter/`Admin` issue deletion; author/`Admin` comment deletion) and unauthenticated access.
3. **Issue Numbering:** Each project tracks a sequential counter (derived from existing project issues) to assign human-readable keys like `CORE-1`, `CORE-2`.
4. **Due Dates:** Stored as calendar `DATE` values (UTC date comparison for overdue checks).

### Out-of-Scope Items (Future Roadmap)
- Email / Slack notifications and password-reset emails
- File/screenshot attachments on issues
- Custom per-project workflows or sprint/Kanban drag-and-drop boards
- Multi-tenancy / organization isolation
- OAuth2 social login (Google/GitHub SSO)

---

## 5. Three-Sprint Agile Plan

### Sprint 1: Foundation (Week 1)
- **Sprint Goal:** Establish clean layered architecture, database persistence, JWT authentication, and Projects CRUD with automated tests.
- **Deliverables:** Project scaffolding, config & DB setup, `User` & `Project` ORM models, password hashing & JWT utilities, Auth & Projects routers/services/repositories, unit & API integration tests.
- **Definition of Done:** All auth & project endpoints documented in Swagger, PEP 8 compliant, passing pytest suite.

### Sprint 2: Core Issue Tracking (Week 2)
- **Sprint Goal:** Deliver complete issue lifecycle management, strict workflow rules, collaboration, auditability, and search/filtering.
- **Deliverables:** `Issue`, `Comment`, and `ActivityLog` models/repositories/services, status workflow state machine, comment endpoints, activity recording, search/filter/sort/pagination, comprehensive service & API tests.
- **Definition of Done:** Invalid workflow transitions blocked and tested, activity log verified for edits, pagination & filter combinations covered by tests.

### Sprint 3: Dashboard, Web UI, DevOps & Documentation (Week 3)
- **Sprint Goal:** Deliver user-facing dashboard, Jinja2 web interface, centralized error handling, structured logging, containerization, and CI/CD.
- **Deliverables:** Dashboard aggregation API, Jinja2 templates & CSS, centralized exception handlers, request logging middleware, `Dockerfile`, `docker-compose.yml`, GitHub Actions CI workflow, test-case matrix, final README, >=80% service test coverage.
- **Definition of Done:** Docker container starts cleanly, GitHub Actions workflow runs pytest + coverage on push, documentation complete.

---

## 6. Product Backlog (GitHub Issues List)

| Issue # | Title | Sprint | Labels | Story Points |
| :--- | :--- | :--- | :--- | :---: |
| **#1** | Initialize FastAPI project structure, config, and SQLAlchemy DB layer | Sprint 1 | `setup`, `backend` | 2 |
| **#2** | Implement User model, bcrypt hashing, and JWT auth endpoints | Sprint 1 | `auth`, `security` | 5 |
| **#3** | Implement Role-Based Access Control (Admin/Member) dependencies | Sprint 1 | `auth`, `security` | 3 |
| **#4** | Build Projects CRUD API with Admin-only delete and tests | Sprint 1 | `feature`, `projects` | 3 |
| **#5** | Build Issues CRUD API with auto-generated project issue keys | Sprint 2 | `feature`, `issues` | 5 |
| **#6** | Implement status workflow state machine and transition validation | Sprint 2 | `feature`, `business-logic` | 3 |
| **#7** | Implement Issue Comments API with author/Admin delete guard | Sprint 2 | `feature`, `comments` | 3 |
| **#8** | Implement Activity Log service to audit issue changes | Sprint 2 | `feature`, `audit` | 3 |
| **#9** | Add search, multi-criteria filtering, sorting, and pagination to Issues | Sprint 2 | `feature`, `search` | 5 |
| **#10** | Build Dashboard summary endpoint (counts, overdue, assigned-to-me) | Sprint 3 | `feature`, `dashboard` | 3 |
| **#11** | Build Jinja2 templates and CSS for Auth, Dashboard, Projects, Issues | Sprint 3 | `frontend`, `ui` | 5 |
| **#12** | Add centralized exception handling and structured request logging | Sprint 3 | `ops`, `quality` | 2 |
| **#13** | Containerize app with Dockerfile and docker-compose.yml | Sprint 3 | `devops`, `docker` | 2 |
| **#14** | Configure GitHub Actions CI pipeline for automated pytest & coverage | Sprint 3 | `devops`, `ci` | 2 |
| **#15** | Write formal test-case document and portfolio README | Sprint 3 | `docs`, `qa` | 2 |
