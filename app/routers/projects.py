"""Projects CRUD API endpoints."""

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_admin
from app.models.project import Project
from app.models.user import User
from app.schemas.project import ProjectCreate, ProjectResponse, ProjectUpdate
from app.services.project_service import ProjectService

router = APIRouter(prefix="/api/v1/projects", tags=["Projects"])


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Project:
    """Create a new project."""
    return ProjectService(db).create_project(payload, actor=current_user)


@router.get("", response_model=list[ProjectResponse])
def list_projects(
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Project]:
    """List all projects."""
    return ProjectService(db).list_projects()


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: int,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Project:
    """Get a single project by ID."""
    return ProjectService(db).get_project(project_id)


@router.patch("/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Project:
    """Update project metadata."""
    return ProjectService(db).update_project(project_id, payload)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: int,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a project (Admin only)."""
    ProjectService(db).delete_project(project_id, actor=admin_user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
