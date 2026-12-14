"""Data access methods for Issue entities including filtering and dashboard queries."""

from datetime import date

from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.enums import IssueStatus
from app.models.issue import Issue


class IssueRepository:
    """Encapsulates SQLAlchemy queries for Issue records."""

    SORT_COLUMNS = {
        "created_at": Issue.created_at,
        "updated_at": Issue.updated_at,
        "due_date": Issue.due_date,
        "priority": Issue.priority,
        "status": Issue.status,
        "title": Issue.title,
        "id": Issue.id,
    }

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, issue_id: int) -> Issue | None:
        """Fetch an issue with reporter and assignee loaded."""
        stmt = (
            select(Issue)
            .options(joinedload(Issue.reporter), joinedload(Issue.assignee))
            .where(Issue.id == issue_id)
        )
        return self.db.scalars(stmt).first()

    def get_next_issue_number(self, project_id: int) -> int:
        """Compute the next sequential issue number for a project safely."""
        stmt = select(Issue.issue_key).where(Issue.project_id == project_id)
        keys = list(self.db.scalars(stmt).all())
        max_num = 0
        for key in keys:
            parts = key.rsplit("-", 1)
            if len(parts) == 2 and parts[1].isdigit():
                max_num = max(max_num, int(parts[1]))
        return max_num + 1

    def search_and_filter(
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
    ) -> tuple[list[Issue], int]:
        """Filter, sort, and paginate issues; returns (items, total_count)."""
        stmt = select(Issue).options(
            joinedload(Issue.reporter),
            joinedload(Issue.assignee),
        )
        count_stmt = select(func.count(Issue.id))

        filters = []
        if q:
            pattern = f"%{q.strip()}%"
            filters.append(
                or_(
                    Issue.title.ilike(pattern),
                    Issue.description.ilike(pattern),
                    Issue.issue_key.ilike(pattern),
                )
            )
        if project_id is not None:
            filters.append(Issue.project_id == project_id)
        if status:
            filters.append(Issue.status == status)
        if priority:
            filters.append(Issue.priority == priority)
        if issue_type:
            filters.append(Issue.type == issue_type)
        if assignee_id is not None:
            filters.append(Issue.assignee_id == assignee_id)
        if reporter_id is not None:
            filters.append(Issue.reporter_id == reporter_id)
        if due_date is not None:
            filters.append(Issue.due_date == due_date)
        if due_before is not None:
            filters.append(Issue.due_date <= due_before)
        if due_after is not None:
            filters.append(Issue.due_date >= due_after)

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total = int(self.db.scalar(count_stmt) or 0)

        sort_col = self.SORT_COLUMNS.get(sort_by, Issue.created_at)
        order_fn = asc if sort_order.lower() == "asc" else desc
        stmt = stmt.order_by(order_fn(sort_col), desc(Issue.id))

        offset = (page - 1) * page_size
        stmt = stmt.offset(offset).limit(page_size)
        items = list(self.db.scalars(stmt).unique().all())
        return items, total

    def create(self, issue: Issue) -> Issue:
        """Persist a new issue record."""
        self.db.add(issue)
        self.db.commit()
        return self.get_by_id(issue.id) or issue

    def save(self, issue: Issue) -> Issue:
        """Commit updates to an existing issue."""
        self.db.add(issue)
        self.db.commit()
        return self.get_by_id(issue.id) or issue

    def delete(self, issue: Issue) -> None:
        """Delete an issue record."""
        self.db.delete(issue)
        self.db.commit()

    def count_total(self) -> int:
        """Return total number of issues."""
        return int(self.db.scalar(select(func.count(Issue.id))) or 0)

    def count_by_status(self) -> dict[str, int]:
        """Return issue counts grouped by status."""
        stmt = select(Issue.status, func.count(Issue.id)).group_by(Issue.status)
        return {row[0]: int(row[1]) for row in self.db.execute(stmt).all()}

    def count_by_priority(self) -> dict[str, int]:
        """Return issue counts grouped by priority."""
        stmt = select(Issue.priority, func.count(Issue.id)).group_by(Issue.priority)
        return {row[0]: int(row[1]) for row in self.db.execute(stmt).all()}

    def list_overdue(self, today: date) -> list[Issue]:
        """Return non-Done issues whose due_date is strictly before today."""
        stmt = (
            select(Issue)
            .options(joinedload(Issue.reporter), joinedload(Issue.assignee))
            .where(
                Issue.due_date.is_not(None),
                Issue.due_date < today,
                Issue.status != IssueStatus.DONE.value,
            )
            .order_by(Issue.due_date.asc(), Issue.id.asc())
        )
        return list(self.db.scalars(stmt).unique().all())

    def list_assigned_to(self, user_id: int) -> list[Issue]:
        """Return issues assigned to a given user, ordered by priority/due date."""
        stmt = (
            select(Issue)
            .options(joinedload(Issue.reporter), joinedload(Issue.assignee))
            .where(Issue.assignee_id == user_id)
            .order_by(Issue.updated_at.desc(), Issue.id.desc())
        )
        return list(self.db.scalars(stmt).unique().all())
