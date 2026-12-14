"""Project request and response schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProjectCreate(BaseModel):
    """Payload to create a new project."""

    key: str = Field(..., min_length=2, max_length=10, pattern=r"^[A-Za-z0-9]+$")
    name: str = Field(..., min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=2000)

    @field_validator("key")
    @classmethod
    def normalize_key(cls, value: str) -> str:
        """Normalize project keys to uppercase."""
        return value.strip().upper()


class ProjectUpdate(BaseModel):
    """Payload to update an existing project."""

    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=2000)


class ProjectResponse(BaseModel):
    """Project response representation."""

    id: int
    key: str
    name: str
    description: str | None
    created_by: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
