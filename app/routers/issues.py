"""Issues CRUD, workflow transitions, comments, and activity log endpoints."""

from datetime import date

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.activity_log import ActivityLog
from app.models.comment import Comment
from app.models.enums import IssuePriority, IssueStatus, IssueType
from app.models.issue import Issue
from app.models.user import User
from app.schemas.activity import ActivityLogResponse
from app.schemas.comment import CommentCreate, CommentResponse
from app.schemas.issue import (
    IssueCreate,
    IssueResponse,
    IssueStatusUpdate,
    IssueUpdate,
    PaginatedIssuesResponse,
)
from app.services.comment_service import CommentService
from app.services.issue_service import IssueService

router = APIRouter(prefix="/api/v1", tags=["Issues"])


@router.post("/issues", response_model=IssueResponse, status_code=status.HTTP_201_CREATED)
def create_issue(
    payload: IssueCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Issue:
    """Create a new issue in 'To Do' status."""
    return IssueService(db).create_issue(payload, reporter=current_user)


@router.get("/issues", response_model=PaginatedIssuesResponse)
def list_issues(
    q: str | None = Query(default=None, description="Search title, description, or issue key"),
    project_id: int | None = None,
    status_filter: IssueStatus | None = Query(default=None, alias="status"),
    priority: IssuePriority | None = None,
    issue_type: IssueType | None = Query(default=None, alias="type"),
    assignee_id: int | None = None,
    reporter_id: int | None = None,
    due_date: date | None = None,
    due_before: date | None = None,
    due_after: date | None = None,
    sort_by: str = Query(
        default="created_at",
        pattern="^(created_at|updated_at|due_date|priority|status|title|id)$",
    ),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedIssuesResponse:
    """Search, filter, sort, and paginate issues."""
    return IssueService(db).list_issues(
        q=q,
        project_id=project_id,
        status=status_filter.value if status_filter else None,
        priority=priority.value if priority else None,
        issue_type=issue_type.value if issue_type else None,
        assignee_id=assignee_id,
        reporter_id=reporter_id,
        due_date=due_date,
        due_before=due_before,
        due_after=due_after,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )


@router.get("/issues/{issue_id}", response_model=IssueResponse)
def get_issue(
    issue_id: int,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Issue:
    """Get a single issue by ID."""
    return IssueService(db).get_issue(issue_id)


@router.patch("/issues/{issue_id}", response_model=IssueResponse)
def update_issue(
    issue_id: int,
    payload: IssueUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Issue:
    """Update issue fields and enforce status workflow rules if status is provided."""
    return IssueService(db).update_issue(issue_id, payload, actor=current_user)


@router.patch("/issues/{issue_id}/status", response_model=IssueResponse)
def transition_issue_status(
    issue_id: int,
    payload: IssueStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Issue:
    """Transition an issue to a valid next status."""
    return IssueService(db).transition_status(issue_id, payload.status, actor=current_user)


@router.delete("/issues/{issue_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_issue(
    issue_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete an issue (allowed for reporter or Admin)."""
    IssueService(db).delete_issue(issue_id, actor=current_user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/issues/{issue_id}/comments",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_comment(
    issue_id: int,
    payload: CommentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Comment:
    """Add a comment to an issue."""
    return CommentService(db).add_comment(issue_id, payload, author=current_user)


@router.get("/issues/{issue_id}/comments", response_model=list[CommentResponse])
def list_comments(
    issue_id: int,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Comment]:
    """List all comments for an issue."""
    return CommentService(db).list_comments(issue_id)


@router.delete("/comments/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_comment(
    comment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a comment (allowed for author or Admin)."""
    CommentService(db).delete_comment(comment_id, actor=current_user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/issues/{issue_id}/activities", response_model=list[ActivityLogResponse])
def list_issue_activities(
    issue_id: int,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ActivityLog]:
    """List chronological audit log entries for an issue."""
    return IssueService(db).list_activities(issue_id)
