"""Comment request and response schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.user import UserSummary


class CommentCreate(BaseModel):
    """Payload to add a comment to an issue."""

    body: str = Field(..., min_length=1, max_length=3000)


class CommentResponse(BaseModel):
    """Issue comment response."""

    id: int
    issue_id: int
    author_id: int
    body: str
    created_at: datetime
    author: UserSummary | None = None

    model_config = ConfigDict(from_attributes=True)
