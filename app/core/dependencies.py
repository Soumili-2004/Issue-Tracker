"""FastAPI dependencies for authentication and role-based authorization."""

from fastapi import Depends, Request
from fastapi.security import OAuth2PasswordBearer
import jwt
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_access_token
from app.models.enums import UserRole
from app.models.user import User
from app.repositories.user_repo import UserRepository

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token", auto_error=False)


def _extract_token(request: Request, bearer_token: str | None) -> str | None:
    """Resolve JWT token from Authorization header first, then HTTP-only cookie."""
    if bearer_token:
        return bearer_token
    cookie_token = request.cookies.get("access_token")
    if cookie_token:
        return cookie_token.removeprefix("Bearer ").strip()
    return None


def get_current_user(
    request: Request,
    bearer_token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Return the authenticated active user or raise UnauthorizedError."""
    token = _extract_token(request, bearer_token)
    if not token:
        raise UnauthorizedError("Authentication required.")

    try:
        payload = decode_access_token(token)
        user_id_raw = payload.get("sub")
        if user_id_raw is None:
            raise UnauthorizedError("Invalid authentication token.")
        user_id = int(user_id_raw)
    except (jwt.PyJWTError, ValueError) as exc:
        raise UnauthorizedError("Invalid or expired authentication token.") from exc

    user = UserRepository(db).get_by_id(user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError("User account not found or inactive.")
    return user


def get_optional_user(
    request: Request,
    db: Session = Depends(get_db),
) -> User | None:
    """Return authenticated user if valid cookie/header exists, otherwise None."""
    auth_header = request.headers.get("Authorization")
    bearer = None
    if auth_header and auth_header.lower().startswith("bearer "):
        bearer = auth_header.split(" ", 1)[1].strip()
    token = _extract_token(request, bearer)
    if not token:
        return None
    try:
        payload = decode_access_token(token)
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        return None
    user = UserRepository(db).get_by_id(user_id)
    return user if user and user.is_active else None


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Ensure the current user has Admin role."""
    if current_user.role != UserRole.ADMIN.value:
        raise ForbiddenError("Admin privileges required for this action.")
    return current_user
