"""Authentication and user management service."""

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, UnauthorizedError
from app.core.security import create_access_token, hash_password, verify_password
from app.models.enums import UserRole
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse


class AuthService:
    """Handles user registration, login, and role management."""

    def __init__(self, db: Session) -> None:
        self.repo = UserRepository(db)

    def register(self, payload: RegisterRequest) -> User:
        """Register a new user; the very first user is granted Admin role."""
        if self.repo.get_by_username(payload.username):
            raise ConflictError(f"Username '{payload.username}' is already taken.")
        if self.repo.get_by_email(str(payload.email)):
            raise ConflictError(f"Email '{payload.email}' is already registered.")

        # Bootstrap Admin: first user in an empty system becomes Admin.
        assigned_role = UserRole.ADMIN.value if self.repo.count() == 0 else UserRole.MEMBER.value

        user = User(
            username=payload.username.strip(),
            email=str(payload.email).lower(),
            full_name=payload.full_name.strip(),
            hashed_password=hash_password(payload.password),
            role=assigned_role,
        )
        return self.repo.create(user)

    def authenticate(self, payload: LoginRequest) -> TokenResponse:
        """Verify username/email and password and return a JWT access token."""
        identifier = payload.username.strip()
        user = self.repo.get_by_username(identifier) or self.repo.get_by_email(identifier.lower())
        if user is None or not verify_password(payload.password, user.hashed_password):
            raise UnauthorizedError("Invalid username or password.")
        if not user.is_active:
            raise UnauthorizedError("User account is inactive.")

        token = create_access_token(subject=user.id, role=user.role)
        return TokenResponse(access_token=token)

    def list_users(self) -> list[User]:
        """Return all registered users."""
        return self.repo.list_all()

    def update_user_role(self, target_user_id: int, new_role: UserRole, actor: User) -> User:
        """Allow an Admin to update a user's role."""
        if actor.role != UserRole.ADMIN.value:
            raise ForbiddenError("Only Admins can change user roles.")
        user = self.repo.get_by_id(target_user_id)
        if user is None:
            raise NotFoundError(f"User {target_user_id} not found.")
        user.role = new_role.value
        return self.repo.save(user)
