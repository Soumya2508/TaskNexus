"""Role-based access control middleware — FastAPI dependency."""

from fastapi import Depends, HTTPException, status

from src.middleware.auth import get_current_user, CurrentUser
from src.utils.logger import get_logger

logger = get_logger("middleware.role")


async def require_admin(
    current_user: CurrentUser = Depends(get_current_user),
) -> CurrentUser:
    """
    FastAPI dependency — requires the current user to have 'admin' role.
    Chains with get_current_user to first validate JWT.
    """
    if current_user.role != "admin":
        logger.warning(
            "admin_access_denied",
            user_id=str(current_user.id),
            role=current_user.role,
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "success": False,
                "message": "Admin access required",
                "error_code": "ADMIN_REQUIRED",
            },
        )
    return current_user
