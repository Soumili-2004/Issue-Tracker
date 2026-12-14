# Mini Issue Tracker

A lightweight Jira-style issue tracking web application built with **FastAPI**, **SQLAlchemy**, **Pydantic**, **JWT authentication**, and **Jinja2** templates. Designed following full SDLC practices—from requirements and low-level design to layered implementation, automated testing, containerization, and CI.

---

## Features

- **Authentication & RBAC:** User registration and login with `bcrypt` password hashing and JWT bearer tokens (`Admin` and `Member` roles). First registered user is bootstrapped as `Admin`.
- **Projects Management:** Create, view, update, and (Admin-only) delete projects with unique uppercase keys (e.g., `MIT`).
- **Issue Tracking:** Log `Bug`, `Task`, or `Story` issues with priority (`Low`, `Medium`, `High`, `Critical`), assignee, reporter, due date, and auto-generated project keys (`MIT-1`, `MIT-2`, ...).
- **Enforced Workflow Rules:** Strict state transitions (`To Do -> In Progress -> In Review -> Done`, with reopening allowed only from `Done -> In Progress`).
- **Collaboration & Audit Trail:** Issue comments (author/Admin delete guard) and automatic activity logs recording who changed which field, old/new values, and timestamps.
- **Search, Filter, Sort & Pagination:** Filter by keyword (`q`), project, status, priority, type, assignee, and due date ranges; sort and paginate results.
- **Team Dashboard & Web UI:** Server-rendered Jinja2 interface with minimal CSS showing status/priority counts, overdue issues, and "Assigned to Me" lists, plus interactive Swagger UI at `/docs`.
- **Production Readiness:** Centralized exception handling, structured JSON logging with `X-Request-ID`, environment-based config (`.env`), SQLite by default with zero-code PostgreSQL swap via `DATABASE_URL`, Docker, and GitHub Actions CI.

---

## Tech Stack

- **Backend:** Python 3.11+, FastAPI, Uvicorn
- **Database & ORM:** SQLAlchemy 2.x, SQLite (swappable to PostgreSQL via `DATABASE_URL`)
- **Validation & Config:** Pydantic v2, `pydantic-settings`, `python-dotenv`
- **Security:** `PyJWT`, `bcrypt`
- **Frontend:** Jinja2 templates + minimal CSS
- **Testing & CI:** `pytest`, `pytest-cov`, `httpx` (`TestClient`), GitHub Actions
- **Containers:** Docker, Docker Compose

---

## Architecture

```text
HTTP Request (REST JSON or Browser Form)
       │
       ▼
┌──────────────────────────────┐
│  Routers (app/routers/)      │  FastAPI endpoints & Jinja2 HTML views
└──────────────┬───────────────┘
               │ Pydantic Schemas (app/schemas/)
               ▼
┌──────────────────────────────┐
│  Services (app/services/)    │  Workflow rules, RBAC, activity logging
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────┐
│  Repositories (app/repos/)   │  SQLAlchemy ORM queries (app/models/)
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────┐
│  SQLite / PostgreSQL         │  Configured via DATABASE_URL env var
└──────────────────────────────┘
```

### SDLC Documentation
- [Phase 1: Requirements, User Stories & 3-Sprint Agile Plan](docs/requirements.md)
- [Phase 2: Low-Level Design, ER Diagram & API Reference](docs/design.md)
- [Phase 6: Formal Test Cases Matrix](docs/test_cases.md)

---

## Setup & Run Instructions

### 1. Local Setup (Virtual Environment)

```bash
# 1. Create and activate a virtual environment
python -m venv .venv

# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment variables
cp .env.example .env   # On Windows PowerShell: Copy-Item .env.example .env

# 4. Run the application
uvicorn app.main:app --reload
```

Open in your browser:
- **Web UI:** http://127.0.0.1:8000
- **Swagger API Docs:** http://127.0.0.1:8000/docs
- **Health Check:** http://127.0.0.1:8000/health

### 2. Switching to PostgreSQL
Update `DATABASE_URL` in `.env` (and install a PostgreSQL driver such as `psycopg[binary]`):
```env
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/issue_tracker
```

### 3. Run with Docker & Docker Compose

```bash
docker compose up --build
```
The app will be available at `http://localhost:8000`, with SQLite data persisted in the `tracker_data` Docker volume.

---

## API Usage Examples (curl)

```bash
# 1. Register first user (automatically Admin)
curl -X POST http://127.0.0.1:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","email":"alice@example.com","full_name":"Alice Admin","password":"Password123"}'

# 2. Log in to get JWT token
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","password":"Password123"}' | python -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# 3. Create a project
curl -X POST http://127.0.0.1:8000/api/v1/projects \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"key":"MIT","name":"Mini Issue Tracker","description":"Team board"}'

# 4. Create an issue
curl -X POST http://127.0.0.1:8000/api/v1/issues \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"project_id":1,"title":"Fix login timeout","type":"Bug","priority":"High","due_date":"2026-12-31"}'

# 5. Transition status (To Do -> In Progress)
curl -X PATCH http://127.0.0.1:8000/api/v1/issues/1/status \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"status":"In Progress"}'

# 6. View dashboard
curl -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8000/api/v1/dashboard
```

---

## Running Tests & Coverage

```bash
pytest --cov=app/services --cov-report=term-missing
```

To enforce the minimum 80% service coverage threshold (same command used in GitHub Actions CI):
```bash
pytest --cov=app/services --cov-report=term-missing --cov-fail-under=80
```

---

## Future Improvements

- Database schema migrations using Alembic for zero-downtime production upgrades
- Email / Slack webhook notifications on issue assignment and overdue reminders
- Kanban board drag-and-drop view and sprint velocity charts
- File attachments on issues and comments
- Refresh token rotation and rate limiting on authentication endpoints
