"""ActivityLog response schema."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.user import UserSummary


class ActivityLogResponse(BaseModel):
    """Audit trail entry for an issue change."""

    id: int
    issue_id: int
    actor_id: int
    action: str
    field_name: str | None
    old_value: str | None
    new_value: str | None
    created_at: datetime
    actor: UserSummary | None = None

    model_config = ConfigDict(from_attributes=True)
