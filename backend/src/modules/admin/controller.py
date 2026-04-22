"""Admin module — controller (HTTP translation layer)."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.admin.service import (
    get_all_users,
    get_all_tasks,
    get_tasks_by_user,
    AdminServiceError,
)
from src.utils.response import success_response, error_response
from src.utils.logger import get_logger

logger = get_logger("modules.admin.controller")


async def handle_list_users(db: AsyncSession) -> tuple[dict, int]:
    """Controller: list all users."""
    try:
        logger.info("admin_list_users_request")
        result = await get_all_users(db=db)
        return success_response(message="Users retrieved successfully", data=result), 200
    except AdminServiceError as e:
        return error_response(message=e.message, error_code=e.error_code), e.status


async def handle_list_all_tasks(db: AsyncSession) -> tuple[dict, int]:
    """Controller: list all tasks across all users."""
    try:
        logger.info("admin_list_all_tasks_request")
        result = await get_all_tasks(db=db)
        return success_response(message="All tasks retrieved successfully", data=result), 200
    except AdminServiceError as e:
        return error_response(message=e.message, error_code=e.error_code), e.status


async def handle_list_user_tasks(user_id: UUID, db: AsyncSession) -> tuple[dict, int]:
    """Controller: list all tasks for a specific user."""
    try:
        logger.info("admin_list_user_tasks_request", target_user_id=str(user_id))
        result = await get_tasks_by_user(db=db, user_id=user_id)
        return success_response(
            message="User tasks retrieved successfully", data=result
        ), 200
    except AdminServiceError as e:
        return error_response(message=e.message, error_code=e.error_code), e.status
