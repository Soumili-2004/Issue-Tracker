"""Data access methods for Project entities."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.project import Project


class ProjectRepository:
    """Encapsulates SQLAlchemy queries for Project records."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, project_id: int) -> Project | None:
        """Fetch a project by primary key."""
        return self.db.get(Project, project_id)

    def get_by_key(self, key: str) -> Project | None:
        """Fetch a project by its unique uppercase key."""
        stmt = select(Project).where(Project.key == key.upper())
        return self.db.scalars(stmt).first()

    def list_all(self) -> list[Project]:
        """Return all projects ordered by newest first."""
        stmt = select(Project).order_by(Project.created_at.desc(), Project.id.desc())
        return list(self.db.scalars(stmt).all())

    def create(self, project: Project) -> Project:
        """Persist a new project record."""
        self.db.add(project)
        self.db.commit()
        self.db.refresh(project)
        return project

    def save(self, project: Project) -> Project:
        """Commit updates to an existing project."""
        self.db.add(project)
        self.db.commit()
        self.db.refresh(project)
        return project

    def delete(self, project: Project) -> None:
        """Delete a project record."""
        self.db.delete(project)
        self.db.commit()
