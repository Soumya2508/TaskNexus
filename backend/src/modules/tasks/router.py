"""Tasks module — route definitions."""

from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.session import get_db
from src.middleware.auth import get_current_user, CurrentUser
from src.modules.tasks.schemas import TaskCreate, TaskUpdate
from src.modules.tasks.controller import (
    handle_create_task,
    handle_list_tasks,
    handle_get_task,
    handle_update_task,
    handle_delete_task,
)

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.post("", summary="Create a new task")
async def create(
    payload: TaskCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    body, status_code = await handle_create_task(payload, current_user, db)
    return JSONResponse(content=body, status_code=status_code)


@router.get("", summary="List all tasks for the current user")
async def list_tasks(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    body, status_code = await handle_list_tasks(current_user, db)
    return JSONResponse(content=body, status_code=status_code)


@router.get("/{task_id}", summary="Get a specific task by ID")
async def get_task(
    task_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    body, status_code = await handle_get_task(task_id, current_user, db)
    return JSONResponse(content=body, status_code=status_code)


@router.put("/{task_id}", summary="Update a task")
async def update(
    task_id: UUID,
    payload: TaskUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    body, status_code = await handle_update_task(task_id, payload, current_user, db)
    return JSONResponse(content=body, status_code=status_code)


@router.delete("/{task_id}", summary="Delete a task")
async def delete(
    task_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    body, status_code = await handle_delete_task(task_id, current_user, db)
    return JSONResponse(content=body, status_code=status_code)
