"""Admin module — service layer (pure business logic, NO FastAPI imports)."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.user import User
from src.models.task import Task
from src.utils.logger import get_logger

logger = get_logger("modules.admin.service")


class AdminServiceError(Exception):
    """Custom exception for admin service failures."""

    def __init__(self, message: str, error_code: str, status: int = 400):
        self.message = message
        self.error_code = error_code
        self.status = status
        super().__init__(message)


def _user_to_dict(user: User) -> dict:
    return {
        "id": str(user.id),
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


def _task_to_dict(task: Task) -> dict:
    return {
        "id": str(task.id),
        "title": task.title,
        "description": task.description,
        "status": task.status,
        "priority": task.priority,
        "user_id": str(task.user_id),
        "created_at": task.created_at.isoformat() if task.created_at else None,
        "updated_at": task.updated_at.isoformat() if task.updated_at else None,
    }


async def get_all_users(db: AsyncSession) -> list[dict]:
    """Get all registered users (admin only)."""
    stmt = select(User).order_by(User.created_at.desc())
    result = await db.execute(stmt)
    users = result.scalars().all()

    logger.info("admin_listed_users", count=len(users))
    return [_user_to_dict(u) for u in users]


async def get_all_tasks(db: AsyncSession) -> list[dict]:
    """Get all tasks across all users (admin only)."""
    stmt = select(Task).order_by(Task.created_at.desc())
    result = await db.execute(stmt)
    tasks = result.scalars().all()

    logger.info("admin_listed_all_tasks", count=len(tasks))
    return [_task_to_dict(t) for t in tasks]


async def get_tasks_by_user(db: AsyncSession, user_id: UUID) -> list[dict]:
    """Get all tasks for a specific user (admin only)."""
    # Verify user exists
    user_stmt = select(User).where(User.id == user_id)
    user_result = await db.execute(user_stmt)
    user = user_result.scalar_one_or_none()

    if not user:
        raise AdminServiceError(
            message="User not found",
            error_code="USER_NOT_FOUND",
            status=404,
        )

    stmt = select(Task).where(Task.user_id == user_id).order_by(Task.created_at.desc())
    result = await db.execute(stmt)
    tasks = result.scalars().all()

    logger.info("admin_listed_user_tasks", target_user_id=str(user_id), count=len(tasks))
    return [_task_to_dict(t) for t in tasks]
