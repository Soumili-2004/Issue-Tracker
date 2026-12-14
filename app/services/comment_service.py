"""Issue comments service with audit logging and ownership checks."""

from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.activity_log import ActivityLog
from app.models.comment import Comment
from app.models.enums import UserRole
from app.models.user import User
from app.repositories.activity_repo import ActivityRepository
from app.repositories.comment_repo import CommentRepository
from app.repositories.issue_repo import IssueRepository
from app.schemas.comment import CommentCreate


class CommentService:
    """Handles adding, listing, and deleting comments on issues."""

    def __init__(self, db: Session) -> None:
        self.comment_repo = CommentRepository(db)
        self.issue_repo = IssueRepository(db)
        self.activity_repo = ActivityRepository(db)

    def add_comment(self, issue_id: int, payload: CommentCreate, author: User) -> Comment:
        """Add a comment to an issue and record a comment_added activity entry."""
        if self.issue_repo.get_by_id(issue_id) is None:
            raise NotFoundError(f"Issue {issue_id} not found.")

        body = payload.body.strip()
        comment = Comment(issue_id=issue_id, author_id=author.id, body=body)
        created = self.comment_repo.create(comment)

        preview = body if len(body) <= 120 else f"{body[:117]}..."
        self.activity_repo.create(
            ActivityLog(
                issue_id=issue_id,
                actor_id=author.id,
                action="comment_added",
                field_name="comment",
                old_value=None,
                new_value=preview,
            )
        )
        return created

    def list_comments(self, issue_id: int) -> list[Comment]:
        """List all comments for an issue."""
        if self.issue_repo.get_by_id(issue_id) is None:
            raise NotFoundError(f"Issue {issue_id} not found.")
        return self.comment_repo.list_for_issue(issue_id)

    def delete_comment(self, comment_id: int, actor: User) -> None:
        """Delete a comment; allowed only for the author or an Admin."""
        comment = self.comment_repo.get_by_id(comment_id)
        if comment is None:
            raise NotFoundError(f"Comment {comment_id} not found.")
        if actor.role != UserRole.ADMIN.value and comment.author_id != actor.id:
            raise ForbiddenError("Only the comment author or an Admin can delete this comment.")
        self.comment_repo.delete(comment)
