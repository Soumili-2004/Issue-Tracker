"""Project business logic service."""

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.enums import UserRole
from app.models.project import Project
from app.models.user import User
from app.repositories.project_repo import ProjectRepository
from app.schemas.project import ProjectCreate, ProjectUpdate


class ProjectService:
    """Handles project creation, retrieval, updates, and Admin-only deletion."""

    def __init__(self, db: Session) -> None:
        self.repo = ProjectRepository(db)

    def create_project(self, payload: ProjectCreate, actor: User) -> Project:
        """Create a new project with a unique uppercase key."""
        if self.repo.get_by_key(payload.key):
            raise ConflictError(f"Project with key '{payload.key}' already exists.")

        project = Project(
            key=payload.key,
            name=payload.name.strip(),
            description=payload.description.strip() if payload.description else None,
            created_by=actor.id,
        )
        return self.repo.create(project)

    def list_projects(self) -> list[Project]:
        """Return all projects."""
        return self.repo.list_all()

    def get_project(self, project_id: int) -> Project:
        """Fetch a project by ID or raise NotFoundError."""
        project = self.repo.get_by_id(project_id)
        if project is None:
            raise NotFoundError(f"Project {project_id} not found.")
        return project

    def update_project(self, project_id: int, payload: ProjectUpdate) -> Project:
        """Update project name and/or description."""
        project = self.get_project(project_id)
        updates = payload.model_dump(exclude_unset=True)
        if "name" in updates and updates["name"] is not None:
            project.name = updates["name"].strip()
        if "description" in updates:
            desc = updates["description"]
            project.description = desc.strip() if desc else None
        return self.repo.save(project)

    def delete_project(self, project_id: int, actor: User) -> None:
        """Delete a project; restricted to Admin users."""
        if actor.role != UserRole.ADMIN.value:
            raise ForbiddenError("Only Admins can delete projects.")
        project = self.get_project(project_id)
        self.repo.delete(project)
