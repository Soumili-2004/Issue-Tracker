"""Server-rendered Jinja2 web UI routes (no heavy JS frameworks)."""

from datetime import date
from pathlib import Path

from fastapi import APIRouter, Depends, Form, Query, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_optional_user
from app.core.exceptions import AppException
from app.models.enums import IssuePriority, IssueStatus, IssueType
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest
from app.schemas.comment import CommentCreate
from app.schemas.issue import IssueCreate, IssueUpdate
from app.schemas.project import ProjectCreate
from app.services.auth_service import AuthService
from app.services.comment_service import CommentService
from app.services.dashboard_service import DashboardService
from app.services.issue_service import IssueService, get_allowed_next_statuses
from app.services.project_service import ProjectService

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

router = APIRouter(include_in_schema=False)


def _redirect_login() -> RedirectResponse:
    return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)


def _parse_optional_int(value: str | None) -> int | None:
    if value is None or not value.strip():
        return None
    return int(value)


def _parse_optional_date(value: str | None) -> date | None:
    if value is None or not value.strip():
        return None
    return date.fromisoformat(value.strip())


@router.get("/", response_class=HTMLResponse)
def home(current_user: User | None = Depends(get_optional_user)) -> RedirectResponse:
    """Redirect root URL to dashboard if authenticated, else login."""
    if current_user is None:
        return _redirect_login()
    return RedirectResponse(url="/dashboard", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/login", response_class=HTMLResponse)
def login_page(
    request: Request,
    current_user: User | None = Depends(get_optional_user),
) -> Response:
    """Render login form."""
    if current_user is not None:
        return RedirectResponse(url="/dashboard", status_code=status.HTTP_303_SEE_OTHER)
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"current_user": None, "error": None},
    )


@router.post("/login", response_class=HTMLResponse)
def login_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
) -> Response:
    """Authenticate user from HTML form and set HTTP-only JWT cookie."""
    try:
        token_resp = AuthService(db).authenticate(
            LoginRequest(username=username, password=password)
        )
    except AppException as exc:
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={"current_user": None, "error": exc.detail},
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    response = RedirectResponse(url="/dashboard", status_code=status.HTTP_303_SEE_OTHER)
    response.set_cookie(
        key="access_token",
        value=f"Bearer {token_resp.access_token}",
        httponly=True,
        samesite="lax",
    )
    return response


@router.get("/register", response_class=HTMLResponse)
def register_page(
    request: Request,
    current_user: User | None = Depends(get_optional_user),
) -> Response:
    """Render registration form."""
    if current_user is not None:
        return RedirectResponse(url="/dashboard", status_code=status.HTTP_303_SEE_OTHER)
    return templates.TemplateResponse(
        request=request,
        name="register.html",
        context={"current_user": None, "error": None},
    )


@router.post("/register", response_class=HTMLResponse)
def register_submit(
    request: Request,
    username: str = Form(...),
    email: str = Form(...),
    full_name: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
) -> Response:
    """Create account via HTML form and log the user in."""
    try:
        payload = RegisterRequest(
            username=username,
            email=email,
            full_name=full_name,
            password=password,
        )
        AuthService(db).register(payload)
        token_resp = AuthService(db).authenticate(
            LoginRequest(username=username, password=password)
        )
    except (AppException, ValidationError) as exc:
        detail = exc.detail if isinstance(exc, AppException) else exc.errors()[0]["msg"]
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={"current_user": None, "error": detail},
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    response = RedirectResponse(url="/dashboard", status_code=status.HTTP_303_SEE_OTHER)
    response.set_cookie(
        key="access_token",
        value=f"Bearer {token_resp.access_token}",
        httponly=True,
        samesite="lax",
    )
    return response


@router.post("/logout")
def logout_submit() -> RedirectResponse:
    """Clear auth cookie and return to login page."""
    response = _redirect_login()
    response.delete_cookie("access_token")
    return response


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard_page(
    request: Request,
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> Response:
    """Render team & personal dashboard."""
    if current_user is None:
        return _redirect_login()
    summary = DashboardService(db).get_dashboard(current_user)
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={"current_user": current_user, "summary": summary},
    )


@router.get("/projects", response_class=HTMLResponse)
def projects_page(
    request: Request,
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> Response:
    """Render project list and create form."""
    if current_user is None:
        return _redirect_login()
    projects = ProjectService(db).list_projects()
    return templates.TemplateResponse(
        request=request,
        name="projects.html",
        context={"current_user": current_user, "projects": projects, "error": None},
    )


@router.post("/projects", response_class=HTMLResponse)
def projects_create_submit(
    request: Request,
    key: str = Form(...),
    name: str = Form(...),
    description: str = Form(default=""),
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> Response:
    """Create a project from the web UI."""
    if current_user is None:
        return _redirect_login()
    try:
        payload = ProjectCreate(key=key, name=name, description=description or None)
        ProjectService(db).create_project(payload, actor=current_user)
    except (AppException, ValidationError) as exc:
        detail = exc.detail if isinstance(exc, AppException) else exc.errors()[0]["msg"]
        projects = ProjectService(db).list_projects()
        return templates.TemplateResponse(
            request=request,
            name="projects.html",
            context={"current_user": current_user, "projects": projects, "error": detail},
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    return RedirectResponse(url="/projects", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/projects/{project_id}/delete", response_class=HTMLResponse)
def projects_delete_submit(
    request: Request,
    project_id: int,
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a project (Admin only) from the web UI."""
    if current_user is None:
        return _redirect_login()
    try:
        ProjectService(db).delete_project(project_id, actor=current_user)
    except AppException as exc:
        projects = ProjectService(db).list_projects()
        return templates.TemplateResponse(
            request=request,
            name="projects.html",
            context={"current_user": current_user, "projects": projects, "error": exc.detail},
            status_code=exc.status_code,
        )
    return RedirectResponse(url="/projects", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/issues", response_class=HTMLResponse)
def issues_page(
    request: Request,
    q: str | None = None,
    project_id: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    priority: str | None = None,
    issue_type: str | None = Query(default=None, alias="type"),
    assignee_id: str | None = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    page: int = Query(default=1, ge=1),
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> Response:
    """Render searchable, filterable, paginated issues list and creation form."""
    if current_user is None:
        return _redirect_login()

    parsed_project_id = _parse_optional_int(project_id)
    parsed_assignee_id = _parse_optional_int(assignee_id)

    result = IssueService(db).list_issues(
        q=q or None,
        project_id=parsed_project_id,
        status=status_filter or None,
        priority=priority or None,
        issue_type=issue_type or None,
        assignee_id=parsed_assignee_id,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=15,
    )
    projects = ProjectService(db).list_projects()
    users = AuthService(db).list_users()

    return templates.TemplateResponse(
        request=request,
        name="issues.html",
        context={
            "current_user": current_user,
            "result": result,
            "projects": projects,
            "users": users,
            "statuses": [s.value for s in IssueStatus],
            "priorities": [p.value for p in IssuePriority],
            "types": [t.value for t in IssueType],
            "filters": {
                "q": q or "",
                "project_id": parsed_project_id,
                "status": status_filter or "",
                "priority": priority or "",
                "type": issue_type or "",
                "assignee_id": parsed_assignee_id,
                "sort_by": sort_by,
                "sort_order": sort_order,
            },
            "error": None,
        },
    )


@router.post("/issues", response_class=HTMLResponse)
def issues_create_submit(
    request: Request,
    project_id: int = Form(...),
    title: str = Form(...),
    description: str = Form(default=""),
    issue_type: IssueType = Form(..., alias="type"),
    priority: IssuePriority = Form(...),
    assignee_id: str = Form(default=""),
    due_date: str = Form(default=""),
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> Response:
    """Create a new issue from the web UI."""
    if current_user is None:
        return _redirect_login()
    try:
        payload = IssueCreate(
            project_id=project_id,
            title=title,
            description=description or None,
            type=issue_type,
            priority=priority,
            assignee_id=_parse_optional_int(assignee_id),
            due_date=_parse_optional_date(due_date),
        )
        created = IssueService(db).create_issue(payload, reporter=current_user)
    except (AppException, ValidationError, ValueError) as exc:
        detail = exc.detail if isinstance(exc, AppException) else str(exc)
        result = IssueService(db).list_issues(page=1, page_size=15)
        return templates.TemplateResponse(
            request=request,
            name="issues.html",
            context={
                "current_user": current_user,
                "result": result,
                "projects": ProjectService(db).list_projects(),
                "users": AuthService(db).list_users(),
                "statuses": [s.value for s in IssueStatus],
                "priorities": [p.value for p in IssuePriority],
                "types": [t.value for t in IssueType],
                "filters": {
                    "q": "",
                    "project_id": None,
                    "status": "",
                    "priority": "",
                    "type": "",
                    "assignee_id": None,
                    "sort_by": "created_at",
                    "sort_order": "desc",
                },
                "error": detail,
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    return RedirectResponse(url=f"/issues/{created.id}", status_code=status.HTTP_303_SEE_OTHER)


def _render_issue_detail(
    request: Request,
    db: Session,
    issue_id: int,
    current_user: User,
    error: str | None = None,
    status_code: int = status.HTTP_200_OK,
) -> HTMLResponse:
    issue_service = IssueService(db)
    issue = issue_service.get_issue(issue_id)
    comments = CommentService(db).list_comments(issue_id)
    activities = issue_service.list_activities(issue_id)
    users = AuthService(db).list_users()
    return templates.TemplateResponse(
        request=request,
        name="issue_detail.html",
        context={
            "current_user": current_user,
            "issue": issue,
            "comments": comments,
            "activities": activities,
            "users": users,
            "allowed_next_statuses": get_allowed_next_statuses(issue.status),
            "priorities": [p.value for p in IssuePriority],
            "types": [t.value for t in IssueType],
            "error": error,
        },
        status_code=status_code,
    )


@router.get("/issues/{issue_id}", response_class=HTMLResponse)
def issue_detail_page(
    request: Request,
    issue_id: int,
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> Response:
    """Render issue detail, workflow controls, comments, and activity history."""
    if current_user is None:
        return _redirect_login()
    return _render_issue_detail(request, db, issue_id, current_user)


@router.post("/issues/{issue_id}/status", response_class=HTMLResponse)
def issue_status_submit(
    request: Request,
    issue_id: int,
    target_status: IssueStatus = Form(..., alias="status"),
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> Response:
    """Transition an issue's status from the web UI."""
    if current_user is None:
        return _redirect_login()
    try:
        IssueService(db).transition_status(issue_id, target_status, actor=current_user)
    except AppException as exc:
        return _render_issue_detail(
            request, db, issue_id, current_user, error=exc.detail, status_code=exc.status_code
        )
    return RedirectResponse(url=f"/issues/{issue_id}", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/issues/{issue_id}/edit", response_class=HTMLResponse)
def issue_edit_submit(
    request: Request,
    issue_id: int,
    title: str = Form(...),
    description: str = Form(default=""),
    issue_type: IssueType = Form(..., alias="type"),
    priority: IssuePriority = Form(...),
    assignee_id: str = Form(default=""),
    due_date: str = Form(default=""),
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> Response:
    """Edit issue metadata from the web UI."""
    if current_user is None:
        return _redirect_login()
    try:
        payload = IssueUpdate(
            title=title,
            description=description or None,
            type=issue_type,
            priority=priority,
            assignee_id=_parse_optional_int(assignee_id),
            due_date=_parse_optional_date(due_date),
        )
        IssueService(db).update_issue(issue_id, payload, actor=current_user)
    except (AppException, ValidationError, ValueError) as exc:
        detail = exc.detail if isinstance(exc, AppException) else str(exc)
        return _render_issue_detail(
            request,
            db,
            issue_id,
            current_user,
            error=detail,
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    return RedirectResponse(url=f"/issues/{issue_id}", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/issues/{issue_id}/comments", response_class=HTMLResponse)
def issue_comment_submit(
    request: Request,
    issue_id: int,
    body: str = Form(...),
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> Response:
    """Add a comment from the web UI."""
    if current_user is None:
        return _redirect_login()
    try:
        CommentService(db).add_comment(issue_id, CommentCreate(body=body), author=current_user)
    except (AppException, ValidationError) as exc:
        detail = exc.detail if isinstance(exc, AppException) else exc.errors()[0]["msg"]
        return _render_issue_detail(
            request,
            db,
            issue_id,
            current_user,
            error=detail,
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    return RedirectResponse(url=f"/issues/{issue_id}", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/issues/{issue_id}/delete", response_class=HTMLResponse)
def issue_delete_submit(
    request: Request,
    issue_id: int,
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete an issue from the web UI."""
    if current_user is None:
        return _redirect_login()
    try:
        IssueService(db).delete_issue(issue_id, actor=current_user)
    except AppException as exc:
        return _render_issue_detail(
            request, db, issue_id, current_user, error=exc.detail, status_code=exc.status_code
        )
    return RedirectResponse(url="/issues", status_code=status.HTTP_303_SEE_OTHER)
