"""Models package — import all models here for Alembic auto-detection."""

from src.models.user import User
from src.models.task import Task

__all__ = ["User", "Task"]
