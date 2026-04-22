"""Auth module — controller (HTTP translation layer)."""

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.schemas import RegisterRequest, LoginRequest
from src.modules.auth.service import register_user, authenticate_user, AuthServiceError
from src.utils.response import success_response, error_response
from src.utils.logger import get_logger

logger = get_logger("modules.auth.controller")


async def handle_register(payload: RegisterRequest, db: AsyncSession) -> tuple[dict, int]:
    """
    Controller: translates HTTP register request to service call.
    Returns (response_body, status_code).
    """
    try:
        logger.info("register_request", email=payload.email)
        result = await register_user(
            db=db,
            name=payload.name,
            email=payload.email,
            password=payload.password,
        )
        return success_response(
            message="User registered successfully",
            data=result,
        ), 201
    except AuthServiceError as e:
        return error_response(
            message=e.message,
            error_code=e.error_code,
        ), e.status


async def handle_login(payload: LoginRequest, db: AsyncSession) -> tuple[dict, int]:
    """
    Controller: translates HTTP login request to service call.
    Returns (response_body, status_code).
    """
    try:
        logger.info("login_request", email=payload.email)
        result = await authenticate_user(
            db=db,
            email=payload.email,
            password=payload.password,
        )
        return success_response(
            message="Login successful",
            data=result,
        ), 200
    except AuthServiceError as e:
        return error_response(
            message=e.message,
            error_code=e.error_code,
        ), e.status
