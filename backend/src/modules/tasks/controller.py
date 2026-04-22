"""Tasks module — controller (HTTP translation layer)."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from src.middleware.auth import CurrentUser
from src.modules.tasks.schemas import TaskCreate, TaskUpdate
from src.modules.tasks.service import (
    create_task,
    get_user_tasks,
    get_task_by_id,
    update_task,
    delete_task,
    TaskServiceError,
)
from src.cache.redis import get_cache, set_cache, delete_cache
from src.utils.response import success_response, error_response
from src.utils.logger import get_logger

logger = get_logger("modules.tasks.controller")


async def handle_create_task(
    payload: TaskCreate, current_user: CurrentUser, db: AsyncSession
) -> tuple[dict, int]:
    """Controller: create a new task."""
    try:
        logger.info("create_task_request", user_id=str(current_user.id))
        result = await create_task(
            db=db,
            user_id=current_user.id,
            title=payload.title,
            description=payload.description,
            status=payload.status.value,
            priority=payload.priority.value,
        )
        # Invalidate user's task list cache
        await delete_cache(f"tasks:user:{current_user.id}")
        return success_response(message="Task created successfully", data=result), 201
    except TaskServiceError as e:
        return error_response(message=e.message, error_code=e.error_code), e.status


async def handle_list_tasks(
    current_user: CurrentUser, db: AsyncSession
) -> tuple[dict, int]:
    """Controller: list all tasks for the current user (with Redis caching)."""
    cache_key = f"tasks:user:{current_user.id}"

    # Check cache first
    cached = await get_cache(cache_key)
    if cached is not None:
        logger.info("tasks_list_cache_hit", user_id=str(current_user.id))
        return success_response(message="Tasks retrieved successfully", data=cached), 200

    try:
        result = await get_user_tasks(db=db, user_id=current_user.id)
        # Store in cache
        await set_cache(cache_key, result, ttl=300)
        return success_response(message="Tasks retrieved successfully", data=result), 200
    except TaskServiceError as e:
        return error_response(message=e.message, error_code=e.error_code), e.status


async def handle_get_task(
    task_id: UUID, current_user: CurrentUser, db: AsyncSession
) -> tuple[dict, int]:
    """Controller: get a single task by ID (with Redis caching)."""
    cache_key = f"task:{task_id}"

    # Check cache first
    cached = await get_cache(cache_key)
    if cached is not None:
        # Still need to verify ownership from cached data
        if current_user.role != "admin" and cached.get("user_id") != str(current_user.id):
            return error_response(
                message="You do not have permission to access this task",
                error_code="AUTHORIZATION_FAILED",
            ), 403
        logger.info("task_get_cache_hit", task_id=str(task_id))
        return success_response(message="Task retrieved successfully", data=cached), 200

    try:
        result = await get_task_by_id(
            db=db,
            task_id=task_id,
            user_id=current_user.id,
            user_role=current_user.role,
        )
        # Store in cache
        await set_cache(cache_key, result, ttl=300)
        return success_response(message="Task retrieved successfully", data=result), 200
    except TaskServiceError as e:
        return error_response(message=e.message, error_code=e.error_code), e.status


async def handle_update_task(
    task_id: UUID, payload: TaskUpdate, current_user: CurrentUser, db: AsyncSession
) -> tuple[dict, int]:
    """Controller: update a task."""
    try:
        logger.info("update_task_request", task_id=str(task_id), user_id=str(current_user.id))
        update_data = payload.model_dump(exclude_unset=True)
        # Convert enums to values
        for key, value in update_data.items():
            if hasattr(value, "value"):
                update_data[key] = value.value

        result = await update_task(
            db=db,
            task_id=task_id,
            user_id=current_user.id,
            update_data=update_data,
        )
        # Invalidate caches
        await delete_cache(f"task:{task_id}")
        await delete_cache(f"tasks:user:{current_user.id}")
        return success_response(message="Task updated successfully", data=result), 200
    except TaskServiceError as e:
        return error_response(message=e.message, error_code=e.error_code), e.status


async def handle_delete_task(
    task_id: UUID, current_user: CurrentUser, db: AsyncSession
) -> tuple[dict, int]:
    """Controller: delete a task."""
    try:
        logger.info("delete_task_request", task_id=str(task_id), user_id=str(current_user.id))
        await delete_task(db=db, task_id=task_id, user_id=current_user.id)
        # Invalidate caches
        await delete_cache(f"task:{task_id}")
        await delete_cache(f"tasks:user:{current_user.id}")
        return success_response(message="Task deleted successfully"), 200
    except TaskServiceError as e:
        return error_response(message=e.message, error_code=e.error_code), e.status
