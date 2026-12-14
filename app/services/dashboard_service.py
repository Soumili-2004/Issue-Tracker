"""Dashboard aggregation service."""

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.enums import IssuePriority, IssueStatus
from app.models.user import User
from app.repositories.issue_repo import IssueRepository
from app.schemas.dashboard import DashboardResponse


class DashboardService:
    """Computes summary counts, overdue issues, and personal assignments."""

    def __init__(self, db: Session) -> None:
        self.issue_repo = IssueRepository(db)

    def get_dashboard(self, current_user: User) -> DashboardResponse:
        """Return aggregated metrics for the team and the current user."""
        raw_status_counts = self.issue_repo.count_by_status()
        counts_by_status = {
            status.value: raw_status_counts.get(status.value, 0) for status in IssueStatus
        }

        raw_priority_counts = self.issue_repo.count_by_priority()
        counts_by_priority = {
            priority.value: raw_priority_counts.get(priority.value, 0)
            for priority in IssuePriority
        }

        today = datetime.now(timezone.utc).date()
        overdue_issues = self.issue_repo.list_overdue(today)
        assigned_to_me = self.issue_repo.list_assigned_to(current_user.id)

        return DashboardResponse(
            total_issues=self.issue_repo.count_total(),
            counts_by_status=counts_by_status,
            counts_by_priority=counts_by_priority,
            overdue_issues=overdue_issues,
            assigned_to_me=assigned_to_me,
        )
