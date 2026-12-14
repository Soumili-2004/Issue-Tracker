"""Data access methods for Comment entities."""

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.comment import Comment


class CommentRepository:
    """Encapsulates SQLAlchemy queries for Comment records."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, comment_id: int) -> Comment | None:
        """Fetch a comment by primary key."""
        stmt = (
            select(Comment)
            .options(joinedload(Comment.author))
            .where(Comment.id == comment_id)
        )
        return self.db.scalars(stmt).first()

    def list_for_issue(self, issue_id: int) -> list[Comment]:
        """Return all comments on an issue ordered chronologically."""
        stmt = (
            select(Comment)
            .options(joinedload(Comment.author))
            .where(Comment.issue_id == issue_id)
            .order_by(Comment.created_at.asc(), Comment.id.asc())
        )
        return list(self.db.scalars(stmt).unique().all())

    def create(self, comment: Comment) -> Comment:
        """Persist a new comment."""
        self.db.add(comment)
        self.db.commit()
        return self.get_by_id(comment.id) or comment

    def delete(self, comment: Comment) -> None:
        """Delete a comment."""
        self.db.delete(comment)
        self.db.commit()
