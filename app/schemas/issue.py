"""Issue request, filter, and response schemas."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import IssuePriority, IssueStatus, IssueType
from app.schemas.user import UserSummary


class IssueCreate(BaseModel):
    """Payload to create a new issue."""

    project_id: int
    title: str = Field(..., min_length=3, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    type: IssueType = IssueType.TASK
    priority: IssuePriority = IssuePriority.MEDIUM
    assignee_id: int | None = None
    due_date: date | None = None


class IssueUpdate(BaseModel):
    """Payload to update issue fields (partial update)."""

    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    type: IssueType | None = None
    priority: IssuePriority | None = None
    status: IssueStatus | None = None
    assignee_id: int | None = None
    due_date: date | None = None


class IssueStatusUpdate(BaseModel):
    """Payload for transitioning an issue status."""

    status: IssueStatus


class IssueResponse(BaseModel):
    """Detailed issue response."""

    id: int
    issue_key: str
    project_id: int
    title: str
    description: str | None
    type: IssueType
    priority: IssuePriority
    status: IssueStatus
    reporter_id: int
    assignee_id: int | None
    due_date: date | None
    created_at: datetime
    updated_at: datetime
    reporter: UserSummary | None = None
    assignee: UserSummary | None = None

    model_config = ConfigDict(from_attributes=True)


class PaginatedIssuesResponse(BaseModel):
    """Paginated list of issues."""

    items: list[IssueResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
