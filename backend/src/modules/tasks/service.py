"""Tasks module — service layer (pure business logic, NO FastAPI imports)."""

from uuid import UUID
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.task import Task
from src.utils.logger import get_logger

logger = get_logger("modules.tasks.service")


class TaskServiceError(Exception):
    """Custom exception for task service failures."""

    def __init__(self, message: str, error_code: str, status: int = 400):
        self.message = message
        self.error_code = error_code
        self.status = status
        super().__init__(message)


def _task_to_dict(task: Task) -> dict:
    """Convert a Task ORM instance to a plain dict for serialization."""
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


async def create_task(
    db: AsyncSession,
    user_id: UUID,
    title: str,
    description: Optional[str],
    status: str,
    priority: str,
) -> dict:
    """Create a new task owned by the given user."""
    task = Task(
        title=title,
        description=description,
        status=status,
        priority=priority,
        user_id=user_id,
    )
    db.add(task)
    await db.flush()
    await db.refresh(task)

    logger.info("task_created", task_id=str(task.id), user_id=str(user_id), title=title)
    return _task_to_dict(task)


async def get_user_tasks(db: AsyncSession, user_id: UUID) -> list[dict]:
    """Get all tasks belonging to a specific user."""
    stmt = select(Task).where(Task.user_id == user_id).order_by(Task.created_at.desc())
    result = await db.execute(stmt)
    tasks = result.scalars().all()

    logger.info("tasks_listed", user_id=str(user_id), count=len(tasks))
    return [_task_to_dict(t) for t in tasks]


async def get_task_by_id(
    db: AsyncSession,
    task_id: UUID,
    user_id: UUID,
    user_role: str,
) -> dict:
    """
    Get a single task by ID.
    Enforces ownership: user role can only access own tasks.
    Admin role can access any task.
    """
    stmt = select(Task).where(Task.id == task_id)
    result = await db.execute(stmt)
    task = result.scalar_one_or_none()

    if not task:
        logger.warning("task_not_found", task_id=str(task_id))
        raise TaskServiceError(
            message="Task not found",
            error_code="TASK_NOT_FOUND",
            status=404,
        )

    # Ownership enforcement
    if user_role != "admin" and task.user_id != user_id:
        logger.warning(
            "ownership_violation",
            task_id=str(task_id),
            task_owner=str(task.user_id),
            requesting_user=str(user_id),
        )
        raise TaskServiceError(
            message="You do not have permission to access this task",
            error_code="AUTHORIZATION_FAILED",
            status=403,
        )

    return _task_to_dict(task)


async def update_task(
    db: AsyncSession,
    task_id: UUID,
    user_id: UUID,
    update_data: dict,
) -> dict:
    """
    Update a task. Only the owner can update.
    update_data contains only the fields to modify.
    """
    stmt = select(Task).where(Task.id == task_id)
    result = await db.execute(stmt)
    task = result.scalar_one_or_none()

    if not task:
        raise TaskServiceError(
            message="Task not found",
            error_code="TASK_NOT_FOUND",
            status=404,
        )

    # Strict ownership check — only the owner can update
    if task.user_id != user_id:
        logger.warning(
            "ownership_violation_update",
            task_id=str(task_id),
            task_owner=str(task.user_id),
            requesting_user=str(user_id),
        )
        raise TaskServiceError(
            message="You do not have permission to modify this task",
            error_code="AUTHORIZATION_FAILED",
            status=403,
        )

    # Apply updates
    for field, value in update_data.items():
        if value is not None:
            setattr(task, field, value)

    await db.flush()
    await db.refresh(task)

    logger.info("task_updated", task_id=str(task_id), user_id=str(user_id), fields=list(update_data.keys()))
    return _task_to_dict(task)


async def delete_task(
    db: AsyncSession,
    task_id: UUID,
    user_id: UUID,
) -> None:
    """
    Delete a task. Only the owner can delete.
    """
    stmt = select(Task).where(Task.id == task_id)
    result = await db.execute(stmt)
    task = result.scalar_one_or_none()

    if not task:
        raise TaskServiceError(
            message="Task not found",
            error_code="TASK_NOT_FOUND",
            status=404,
        )

    # Strict ownership check
    if task.user_id != user_id:
        logger.warning(
            "ownership_violation_delete",
            task_id=str(task_id),
            task_owner=str(task.user_id),
            requesting_user=str(user_id),
        )
        raise TaskServiceError(
            message="You do not have permission to delete this task",
            error_code="AUTHORIZATION_FAILED",
            status=403,
        )

    await db.delete(task)
    await db.flush()

    logger.info("task_deleted", task_id=str(task_id), user_id=str(user_id))
