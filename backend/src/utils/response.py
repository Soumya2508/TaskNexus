"""Standardized API response builders."""

from typing import Any, Optional


def success_response(
    message: str,
    data: Any = None,
    status_code: int = 200,
) -> dict:
    """Build a standardized success response payload."""
    response = {
        "success": True,
        "message": message,
    }
    if data is not None:
        response["data"] = data
    return response


def error_response(
    message: str,
    error_code: str,
    status_code: int = 400,
) -> dict:
    """Build a standardized error response payload."""
    return {
        "success": False,
        "message": message,
        "error_code": error_code,
    }
