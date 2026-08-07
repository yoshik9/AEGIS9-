"""
Common / shared Pydantic schemas used across the entire API.
"""

from datetime import datetime
from typing import Any, Generic, TypeVar
import uuid

from pydantic import BaseModel, Field

T = TypeVar("T")


class APIResponse(BaseModel, Generic[T]):
    """
    Standard API envelope — every endpoint wraps its payload in this.

    Example response:
        {
            "success": true,
            "data": { ... },
            "message": null
        }
    """
    success: bool = True
    data: T | None = None
    message: str | None = None


class PaginatedResponse(BaseModel, Generic[T]):
    """Paginated list wrapper."""
    items: list[T]
    total: int
    page: int
    page_size: int
    has_next: bool


class ErrorDetail(BaseModel):
    """Structured error body returned on 4xx / 5xx."""
    code: str
    message: str
    details: dict[str, Any] | None = None
