"""Admin module — route definitions (admin role required)."""

from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.session import get_db
from src.middleware.role import require_admin
from src.middleware.auth import CurrentUser
from src.modules.admin.controller import (
    handle_list_users,
    handle_list_all_tasks,
    handle_list_user_tasks,
)

router = APIRouter(prefix="/admin", tags=["Admin"], dependencies=[Depends(require_admin)])


@router.get("/users", summary="List all registered users")
async def list_users(
    current_user: CurrentUser = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    body, status_code = await handle_list_users(db)
    return JSONResponse(content=body, status_code=status_code)


@router.get("/tasks", summary="List all tasks across all users")
async def list_all_tasks(
    current_user: CurrentUser = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    body, status_code = await handle_list_all_tasks(db)
    return JSONResponse(content=body, status_code=status_code)


@router.get("/users/{user_id}/tasks", summary="List all tasks for a specific user")
async def list_user_tasks(
    user_id: UUID,
    current_user: CurrentUser = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    body, status_code = await handle_list_user_tasks(user_id, db)
    return JSONResponse(content=body, status_code=status_code)
