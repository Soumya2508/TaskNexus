"""Auth module — service layer (pure business logic, NO FastAPI imports)."""

from uuid import UUID
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.user import User
from src.utils.hashing import hash_password, verify_password
from src.utils.jwt import create_access_token
from src.utils.logger import get_logger

logger = get_logger("modules.auth.service")


class AuthServiceError(Exception):
    """Custom exception for auth service failures."""

    def __init__(self, message: str, error_code: str, status: int = 400):
        self.message = message
        self.error_code = error_code
        self.status = status
        super().__init__(message)


async def register_user(
    db: AsyncSession,
    name: str,
    email: str,
    password: str,
) -> dict:
    """
    Register a new user.
    Returns a dict with user data and access token.
    Raises AuthServiceError on duplicate email.
    """
    # Check existing email
    stmt = select(User).where(User.email == email)
    result = await db.execute(stmt)
    existing = result.scalar_one_or_none()

    if existing:
        logger.warning("registration_failed", reason="duplicate_email", email=email)
        raise AuthServiceError(
            message="A user with this email already exists",
            error_code="EMAIL_ALREADY_EXISTS",
            status=409,
        )

    # Create user
    user = User(
        name=name,
        email=email,
        password_hash=hash_password(password),
        role="user",
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)

    # Generate token
    access_token = create_access_token(user_id=user.id, role=user.role)

    logger.info("user_registered", user_id=str(user.id), email=email)

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "role": user.role,
            "created_at": user.created_at,
        },
    }


async def authenticate_user(
    db: AsyncSession,
    email: str,
    password: str,
) -> dict:
    """
    Authenticate a user with email and password.
    Returns a dict with user data and access token.
    Raises AuthServiceError on invalid credentials.
    """
    stmt = select(User).where(User.email == email)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if not user or not verify_password(password, user.password_hash):
        logger.warning("login_failed", reason="invalid_credentials", email=email)
        raise AuthServiceError(
            message="Invalid email or password",
            error_code="INVALID_CREDENTIALS",
            status=401,
        )

    access_token = create_access_token(user_id=user.id, role=user.role)

    logger.info("user_logged_in", user_id=str(user.id), email=email)

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "role": user.role,
            "created_at": user.created_at,
        },
    }
