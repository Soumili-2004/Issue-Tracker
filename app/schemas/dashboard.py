"""Dashboard response schema."""

from pydantic import BaseModel

from app.schemas.issue import IssueResponse


class DashboardResponse(BaseModel):
    """Aggregated team and personal issue metrics."""

    total_issues: int
    counts_by_status: dict[str, int]
    counts_by_priority: dict[str, int]
    overdue_issues: list[IssueResponse]
    assigned_to_me: list[IssueResponse]
