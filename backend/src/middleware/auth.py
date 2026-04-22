"""JWT authentication middleware — FastAPI dependency."""

from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from src.utils.jwt import decode_access_token
from src.utils.logger import get_logger

logger = get_logger("middleware.auth")

security = HTTPBearer()


class CurrentUser:
    """Represents the authenticated user extracted from JWT."""

    def __init__(self, user_id: UUID, role: str):
        self.id = user_id
        self.role = role

    def __repr__(self) -> str:
        return f"<CurrentUser(id={self.id}, role={self.role})>"


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> CurrentUser:
    """
    FastAPI dependency — extracts and validates the JWT from the
    Authorization header. Returns a CurrentUser object.
    """
    token = credentials.credentials
    payload = decode_access_token(token)

    if payload is None:
        logger.warning("auth_failed", reason="invalid_or_expired_token")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "success": False,
                "message": "Invalid or expired authentication token",
                "error_code": "INVALID_TOKEN",
            },
        )

    try:
        user_id = UUID(payload["sub"])
        role = payload["role"]
    except (KeyError, ValueError) as e:
        logger.warning("auth_failed", reason="malformed_token_payload", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "success": False,
                "message": "Malformed authentication token",
                "error_code": "MALFORMED_TOKEN",
            },
        )

    logger.info("auth_success", user_id=str(user_id), role=role)
    return CurrentUser(user_id=user_id, role=role)
