"""Data access methods for ActivityLog entities."""

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.activity_log import ActivityLog


class ActivityRepository:
    """Encapsulates SQLAlchemy queries for ActivityLog records."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_issue(self, issue_id: int) -> list[ActivityLog]:
        """Return activity log entries for an issue ordered oldest to newest."""
        stmt = (
            select(ActivityLog)
            .options(joinedload(ActivityLog.actor))
            .where(ActivityLog.issue_id == issue_id)
            .order_by(ActivityLog.created_at.asc(), ActivityLog.id.asc())
        )
        return list(self.db.scalars(stmt).unique().all())

    def create(self, activity: ActivityLog) -> ActivityLog:
        """Persist a single activity log entry."""
        self.db.add(activity)
        self.db.commit()
        self.db.refresh(activity)
        return activity

    def create_many(self, activities: list[ActivityLog]) -> None:
        """Persist multiple activity log entries in one transaction."""
        if not activities:
            return
        self.db.add_all(activities)
        self.db.commit()
