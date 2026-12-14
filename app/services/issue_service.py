"""Issue lifecycle, status workflow validation, search, and audit logging."""

from datetime import date
import math

from sqlalchemy.orm import Session

from app.core.exceptions import (
    ForbiddenError,
    InvalidStatusTransitionError,
    NotFoundError,
)
from app.models.activity_log import ActivityLog
from app.models.enums import IssueStatus, UserRole
from app.models.issue import Issue
from app.models.user import User
from app.repositories.activity_repo import ActivityRepository
from app.repositories.issue_repo import IssueRepository
from app.repositories.project_repo import ProjectRepository
from app.repositories.user_repo import UserRepository
from app.schemas.issue import IssueCreate, IssueUpdate, PaginatedIssuesResponse

ALLOWED_STATUS_TRANSITIONS: dict[IssueStatus, set[IssueStatus]] = {
    IssueStatus.TO_DO: {IssueStatus.IN_PROGRESS},
    IssueStatus.IN_PROGRESS: {IssueStatus.TO_DO, IssueStatus.IN_REVIEW},
    IssueStatus.IN_REVIEW: {IssueStatus.IN_PROGRESS, IssueStatus.DONE},
    IssueStatus.DONE: {IssueStatus.IN_PROGRESS},
}


def validate_status_transition(current_status: str, target_status: IssueStatus) -> None:
    """Enforce allowed workflow transitions between issue statuses."""
    current = IssueStatus(current_status)
    if target_status == current:
        return
    allowed = ALLOWED_STATUS_TRANSITIONS[current]
    if target_status not in allowed:
        allowed_names = sorted(s.value for s in allowed)
        raise InvalidStatusTransitionError(
            f"Cannot transition issue from '{current.value}' to '{target_status.value}'. "
            f"Allowed next statuses: {allowed_names}."
        )


def get_allowed_next_statuses(current_status: str) -> list[str]:
    """Return sorted list of valid next status values for UI and API hints."""
    current = IssueStatus(current_status)
    return sorted(s.value for s in ALLOWED_STATUS_TRANSITIONS[current])


class IssueService:
    """Handles issue CRUD, workflow rules, search/pagination, and activity logs."""

    TRACKED_FIELDS = (
        "title",
        "description",
        "type",
        "priority",
        "status",
        "assignee_id",
        "due_date",
    )

    def __init__(self, db: Session) -> None:
        self.issue_repo = IssueRepository(db)
        self.project_repo = ProjectRepository(db)
        self.user_repo = UserRepository(db)
        self.activity_repo = ActivityRepository(db)

    def _validate_assignee(self, assignee_id: int | None) -> None:
        if assignee_id is not None and self.user_repo.get_by_id(assignee_id) is None:
            raise NotFoundError(f"Assignee user {assignee_id} not found.")

    def create_issue(self, payload: IssueCreate, reporter: User) -> Issue:
        """Create a new issue in 'To Do' status and record a creation activity."""
        project = self.project_repo.get_by_id(payload.project_id)
        if project is None:
            raise NotFoundError(f"Project {payload.project_id} not found.")

        self._validate_assignee(payload.assignee_id)

        next_number = self.issue_repo.get_next_issue_number(project.id)
        issue_key = f"{project.key}-{next_number}"

        issue = Issue(
            issue_key=issue_key,
            project_id=project.id,
            title=payload.title.strip(),
            description=payload.description.strip() if payload.description else None,
            type=payload.type.value,
            priority=payload.priority.value,
            status=IssueStatus.TO_DO.value,
            reporter_id=reporter.id,
            assignee_id=payload.assignee_id,
            due_date=payload.due_date,
        )
        created = self.issue_repo.create(issue)
        self.activity_repo.create(
            ActivityLog(
                issue_id=created.id,
                actor_id=reporter.id,
                action="created",
                field_name=None,
                old_value=None,
                new_value=created.issue_key,
            )
        )
        return created

    def get_issue(self, issue_id: int) -> Issue:
        """Fetch an issue by ID or raise NotFoundError."""
        issue = self.issue_repo.get_by_id(issue_id)
        if issue is None:
            raise NotFoundError(f"Issue {issue_id} not found.")
        return issue

    def list_issues(
        self,
        *,
        q: str | None = None,
        project_id: int | None = None,
        status: str | None = None,
        priority: str | None = None,
        issue_type: str | None = None,
        assignee_id: int | None = None,
        reporter_id: int | None = None,
        due_date: date | None = None,
        due_before: date | None = None,
        due_after: date | None = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedIssuesResponse:
        """Search, filter, sort, and paginate issues."""
        items, total = self.issue_repo.search_and_filter(
            q=q,
            project_id=project_id,
            status=status,
            priority=priority,
            issue_type=issue_type,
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
        total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
        return PaginatedIssuesResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    def update_issue(self, issue_id: int, payload: IssueUpdate, actor: User) -> Issue:
        """Update editable issue fields, enforce workflow rules, and log changes."""
        issue = self.get_issue(issue_id)
        updates = payload.model_dump(exclude_unset=True)

        if "status" in updates and updates["status"] is not None:
            validate_status_transition(issue.status, updates["status"])

        if "assignee_id" in updates:
            self._validate_assignee(updates["assignee_id"])

        activities: list[ActivityLog] = []
        for field in self.TRACKED_FIELDS:
            if field not in updates:
                continue

            new_val = updates[field]
            if field in ("type", "priority", "status") and new_val is not None:
                new_val = new_val.value
            elif field == "title" and new_val is not None:
                new_val = new_val.strip()
            elif field == "description":
                new_val = new_val.strip() if new_val else None

            old_val = getattr(issue, field)
            if old_val != new_val:
                setattr(issue, field, new_val)
                action = "status_changed" if field == "status" else "updated"
                activities.append(
                    ActivityLog(
                        issue_id=issue.id,
                        actor_id=actor.id,
                        action=action,
                        field_name=field,
                        old_value=str(old_val) if old_val is not None else None,
                        new_value=str(new_val) if new_val is not None else None,
                    )
                )

        updated = self.issue_repo.save(issue)
        self.activity_repo.create_many(activities)
        return updated

    def transition_status(
        self, issue_id: int, target_status: IssueStatus, actor: User
    ) -> Issue:
        """Transition an issue's status and log the change."""
        issue = self.get_issue(issue_id)
        validate_status_transition(issue.status, target_status)

        old_status = issue.status
        if old_status == target_status.value:
            return issue

        issue.status = target_status.value
        updated = self.issue_repo.save(issue)
        self.activity_repo.create(
            ActivityLog(
                issue_id=issue.id,
                actor_id=actor.id,
                action="status_changed",
                field_name="status",
                old_value=old_status,
                new_value=target_status.value,
            )
        )
        return updated

    def delete_issue(self, issue_id: int, actor: User) -> None:
        """Delete an issue; allowed only for the reporter or an Admin."""
        issue = self.get_issue(issue_id)
        if actor.role != UserRole.ADMIN.value and issue.reporter_id != actor.id:
            raise ForbiddenError("Only the issue reporter or an Admin can delete this issue.")
        self.issue_repo.delete(issue)

    def list_activities(self, issue_id: int) -> list[ActivityLog]:
        """Return chronological activity logs for an issue."""
        self.get_issue(issue_id)
        return self.activity_repo.list_for_issue(issue_id)
