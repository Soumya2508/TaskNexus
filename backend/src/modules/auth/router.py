"""Auth module — route definitions."""

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.session import get_db
from src.modules.auth.schemas import RegisterRequest, LoginRequest
from src.modules.auth.controller import handle_register, handle_login

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", summary="Register a new user account")
async def register(payload: RegisterRequest, db: AsyncSession = Depends(get_db)):
    body, status_code = await handle_register(payload, db)
    return JSONResponse(content=body, status_code=status_code)


@router.post("/login", summary="Login with email and password")
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)):
    body, status_code = await handle_login(payload, db)
    return JSONResponse(content=body, status_code=status_code)
