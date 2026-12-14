# Phase 2: Low-Level Design (LLD)

## 1. Layered Architecture

```text
+-------------------------------------------------------------------+
|                   Presentation / Transport Layer                  |
|  - API Routers (app/routers/auth, users, projects, issues, ...)   |
|  - Web UI Router (app/routers/web.py -> Jinja2 HTML Templates)    |
+---------------------------------+---------------------------------+
                                  | Pydantic Schemas (Validation)
                                  v
+-------------------------------------------------------------------+
|                      Business Logic Layer                         |
|  - Services (auth_service, project_service, issue_service,        |
|    comment_service, dashboard_service)                            |
|  - Workflow state machine, RBAC checks, ActivityLog recording     |
+---------------------------------+---------------------------------+
                                  |
                                  v
+-------------------------------------------------------------------+
|                      Data Access Layer                            |
|  - Repositories (user_repo, project_repo, issue_repo,             |
|    comment_repo, activity_repo)                                   |
|  - SQLAlchemy ORM Models (app/models/)                            |
+---------------------------------+---------------------------------+
                                  | SQLAlchemy Engine (DATABASE_URL)
                                  v
+-------------------------------------------------------------------+
|               Database (SQLite / PostgreSQL via env)              |
+-------------------------------------------------------------------+
```

---

## 2. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    USERS {
        int id PK
        string username UK
        string email UK
        string full_name
        string hashed_password
        string role
        bool is_active
        datetime created_at
    }

    PROJECTS {
        int id PK
        string key UK
        string name
        text description
        int created_by FK
        datetime created_at
        datetime updated_at
    }

    ISSUES {
        int id PK
        string issue_key UK
        int project_id FK
        string title
        text description
        string type
        string priority
        string status
        int reporter_id FK
        int assignee_id FK
        date due_date
        datetime created_at
        datetime updated_at
    }

    COMMENTS {
        int id PK
        int issue_id FK
        int author_id FK
        text body
        datetime created_at
    }

    ACTIVITY_LOGS {
        int id PK
        int issue_id FK
        int actor_id FK
        string action
        string field_name
        text old_value
        text new_value
        datetime created_at
    }

    USERS ||--o{ PROJECTS : "creates"
    USERS ||--o{ ISSUES : "reports"
    USERS ||--o{ ISSUES : "assigned_to"
    PROJECTS ||--o{ ISSUES : "contains"
    ISSUES ||--o{ COMMENTS : "has"
    USERS ||--o{ COMMENTS : "authors"
    ISSUES ||--o{ ACTIVITY_LOGS : "tracks"
    USERS ||--o{ ACTIVITY_LOGS : "performs"
```

---

## 3. Issue Status Workflow State Machine

```mermaid
stateDiagram-v2
    [*] --> To_Do
    To_Do --> In_Progress : start work
    In_Progress --> To_Do : move back
    In_Progress --> In_Review : submit for review
    In_Review --> In_Progress : request changes
    In_Review --> Done : approve & complete
    Done --> In_Progress : reopen (only valid target)
```

---

## 4. Module & Class Design

| Module | Responsibility | Key Classes / Functions |
| :--- | :--- | :--- |
| `app/core/config.py` | Load settings from environment / `.env` | `Settings`, `get_settings()` |
| `app/core/database.py` | SQLAlchemy engine & session lifecycle | `Base`, `engine`, `SessionLocal`, `get_db()` |
| `app/core/security.py` | Password hashing (`bcrypt`) & JWT encode/decode | `hash_password()`, `verify_password()`, `create_access_token()`, `decode_access_token()` |
| `app/core/exceptions.py` | Domain exceptions & FastAPI error handlers | `AppException`, `NotFoundError`, `ConflictError`, `ForbiddenError`, `UnauthorizedError`, `InvalidStatusTransitionError` |
| `app/core/logging.py` | Structured logging configuration | `configure_logging()`, `StructuredFormatter` |
| `app/models/enums.py` | Domain enums for Roles, Types, Priorities, Statuses | `UserRole`, `IssueType`, `IssuePriority`, `IssueStatus` |
| `app/models/*.py` | SQLAlchemy ORM table definitions | `User`, `Project`, `Issue`, `Comment`, `ActivityLog` |
| `app/schemas/*.py` | Pydantic request/response contracts | `UserCreate`, `TokenResponse`, `ProjectCreate`, `IssueCreate`, `IssueFilterParams`, `DashboardResponse` |
| `app/repositories/*.py` | Pure DB queries isolated from business rules | `UserRepository`, `ProjectRepository`, `IssueRepository`, `CommentRepository`, `ActivityRepository` |
| `app/services/*.py` | Business rules, workflow checks, RBAC, audit logging | `AuthService`, `ProjectService`, `IssueService`, `CommentService`, `DashboardService` |
| `app/routers/*.py` | HTTP REST endpoints and Jinja2 HTML routes | `auth`, `users`, `projects`, `issues`, `dashboard`, `web` |

---

## 5. Folder Structure

```text
mini-issue-tracker/
├── .github/
│   └── workflows/
│       └── ci.yml
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── core/
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── dependencies.py
│   │   ├── exceptions.py
│   │   ├── logging.py
│   │   └── security.py
│   ├── models/
│   │   ├── enums.py
│   │   ├── user.py
│   │   ├── project.py
│   │   ├── issue.py
│   │   ├── comment.py
│   │   └── activity_log.py
│   ├── schemas/
│   │   ├── auth.py
│   │   ├── user.py
│   │   ├── project.py
│   │   ├── issue.py
│   │   ├── comment.py
│   │   ├── activity.py
│   │   └── dashboard.py
│   ├── repositories/
│   │   ├── user_repo.py
│   │   ├── project_repo.py
│   │   ├── issue_repo.py
│   │   ├── comment_repo.py
│   │   └── activity_repo.py
│   ├── services/
│   │   ├── auth_service.py
│   │   ├── project_service.py
│   │   ├── issue_service.py
│   │   ├── comment_service.py
│   │   └── dashboard_service.py
│   ├── routers/
│   │   ├── auth.py
│   │   ├── users.py
│   │   ├── projects.py
│   │   ├── issues.py
│   │   ├── dashboard.py
│   │   └── web.py
│   ├── static/
│   │   └── css/
│   │       └── style.css
│   └── templates/
│       ├── base.html
│       ├── login.html
│       ├── register.html
│       ├── dashboard.html
│       ├── projects.html
│       ├── issues.html
│       ├── issue_detail.html
│       └── error.html
├── docs/
│   ├── requirements.md
│   ├── design.md
│   └── test_cases.md
├── tests/
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_projects.py
│   ├── test_issues.py
│   ├── test_workflow_comments_activity.py
│   ├── test_dashboard.py
│   └── test_web_ui.py
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── pytest.ini
├── requirements.txt
└── README.md
```

---

## 6. REST API Endpoints & Request/Response Examples

All API endpoints are prefixed with `/api/v1` (except `/health`).

### Auth & Users
| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/auth/register` | Public | Register a new user (first user is `Admin`) |
| `POST` | `/api/v1/auth/login` | Public | Authenticate with JSON and receive JWT |
| `POST` | `/api/v1/auth/token` | Public | OAuth2 form login for Swagger UI |
| `GET` | `/api/v1/auth/me` | Bearer | Get current authenticated user |
| `GET` | `/api/v1/users` | Bearer | List all users |
| `PATCH` | `/api/v1/users/{user_id}/role` | Admin | Update a user's role |

**Example: `POST /api/v1/auth/register`**
```json
// Request
{
  "username": "alice",
  "email": "alice@example.com",
  "full_name": "Alice Johnson",
  "password": "StrongPassword123"
}

// Response (201 Created)
{
  "id": 1,
  "username": "alice",
  "email": "alice@example.com",
  "full_name": "Alice Johnson",
  "role": "Admin",
  "is_active": true,
  "created_at": "2026-12-14T16:00:00Z"
}
```

**Example: `POST /api/v1/auth/login`**
```json
// Request
{
  "username": "alice",
  "password": "StrongPassword123"
}

// Response (200 OK)
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer"
}
```

### Projects
| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/projects` | Bearer | Create a project |
| `GET` | `/api/v1/projects` | Bearer | List all projects |
| `GET` | `/api/v1/projects/{project_id}` | Bearer | Get single project |
| `PATCH` | `/api/v1/projects/{project_id}` | Bearer | Update project name/description |
| `DELETE` | `/api/v1/projects/{project_id}` | Admin | Delete project (cascade deletes issues) |

**Example: `POST /api/v1/projects`**
```json
// Request
{
  "key": "MIT",
  "name": "Mini Issue Tracker",
  "description": "Core tracking platform"
}

// Response (201 Created)
{
  "id": 1,
  "key": "MIT",
  "name": "Mini Issue Tracker",
  "description": "Core tracking platform",
  "created_by": 1,
  "created_at": "2026-12-14T16:05:00Z",
  "updated_at": "2026-12-14T16:05:00Z"
}
```

### Issues, Workflow, Comments & Activity
| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/issues` | Bearer | Create an issue (starts in `To Do`) |
| `GET` | `/api/v1/issues` | Bearer | Search, filter, sort, paginate issues |
| `GET` | `/api/v1/issues/{issue_id}` | Bearer | Get issue detail |
| `PATCH` | `/api/v1/issues/{issue_id}` | Bearer | Update issue fields (validates status transition if status provided) |
| `PATCH` | `/api/v1/issues/{issue_id}/status` | Bearer | Transition issue status |
| `DELETE` | `/api/v1/issues/{issue_id}` | Reporter/Admin | Delete issue |
| `POST` | `/api/v1/issues/{issue_id}/comments` | Bearer | Add comment |
| `GET` | `/api/v1/issues/{issue_id}/comments` | Bearer | List issue comments |
| `DELETE` | `/api/v1/comments/{comment_id}` | Author/Admin | Delete comment |
| `GET` | `/api/v1/issues/{issue_id}/activities` | Bearer | List issue audit trail |

**Example: `POST /api/v1/issues`**
```json
// Request
{
  "project_id": 1,
  "title": "Fix login redirect loop",
  "description": "Cookie expires early on Firefox",
  "type": "Bug",
  "priority": "High",
  "assignee_id": 2,
  "due_date": "2026-12-20"
}

// Response (201 Created)
{
  "id": 1,
  "issue_key": "MIT-1",
  "project_id": 1,
  "title": "Fix login redirect loop",
  "description": "Cookie expires early on Firefox",
  "type": "Bug",
  "priority": "High",
  "status": "To Do",
  "reporter_id": 1,
  "assignee_id": 2,
  "due_date": "2026-12-20",
  "created_at": "2026-12-14T16:10:00Z",
  "updated_at": "2026-12-14T16:10:00Z"
}
```

**Example: Invalid Transition `PATCH /api/v1/issues/1/status`**
```json
// Request
{ "status": "Done" }

// Response (400 Bad Request)
{
  "error_code": "INVALID_STATUS_TRANSITION",
  "detail": "Cannot transition issue from 'To Do' to 'Done'. Allowed next statuses: ['In Progress']."
}
```

### Dashboard
| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/dashboard` | Bearer | Counts by status/priority, overdue issues, assigned-to-me list |
