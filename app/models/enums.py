"""Domain enumerations for user roles and issue metadata."""

from enum import Enum


class UserRole(str, Enum):
    """Supported user roles."""

    ADMIN = "Admin"
    MEMBER = "Member"


class IssueType(str, Enum):
    """Supported issue types."""

    BUG = "Bug"
    TASK = "Task"
    STORY = "Story"


class IssuePriority(str, Enum):
    """Supported issue priority levels."""

    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class IssueStatus(str, Enum):
    """Supported issue workflow statuses."""

    TO_DO = "To Do"
    IN_PROGRESS = "In Progress"
    IN_REVIEW = "In Review"
    DONE = "Done"
