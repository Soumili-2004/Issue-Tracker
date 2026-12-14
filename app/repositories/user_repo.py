"""Data access methods for User entities."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.user import User


class UserRepository:
    """Encapsulates SQLAlchemy queries for User records."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: int) -> User | None:
        """Fetch a user by primary key."""
        return self.db.get(User, user_id)

    def get_by_username(self, username: str) -> User | None:
        """Fetch a user by unique username."""
        stmt = select(User).where(User.username == username)
        return self.db.scalars(stmt).first()

    def get_by_email(self, email: str) -> User | None:
        """Fetch a user by unique email."""
        stmt = select(User).where(User.email == email)
        return self.db.scalars(stmt).first()

    def count(self) -> int:
        """Return total number of registered users."""
        stmt = select(func.count(User.id))
        return int(self.db.scalar(stmt) or 0)

    def list_all(self) -> list[User]:
        """Return all users ordered by ID."""
        stmt = select(User).order_by(User.id.asc())
        return list(self.db.scalars(stmt).all())

    def create(self, user: User) -> User:
        """Persist a new user record."""
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def save(self, user: User) -> User:
        """Commit changes to an existing user record."""
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user
