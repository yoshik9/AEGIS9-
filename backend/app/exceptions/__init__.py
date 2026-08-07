"""
Custom Exceptions
------------------
Centralised application exception hierarchy.

Why a custom hierarchy?
  - FastAPI exception handlers can catch by type (AEGISError vs 500)
  - Every error has a machine-readable `code` for the frontend
  - Avoids scattering HTTPException(status_code=...) calls everywhere

Usage:
    raise ResourceNotFoundError("MetricSnapshot", resource_id)
"""

from fastapi import HTTPException, status


class AEGISError(HTTPException):
    """Base class for all AEGIS application exceptions."""

    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(status_code=status_code, detail={"code": code, "message": message})
        self.code = code
        self.message = message


class ResourceNotFoundError(AEGISError):
    """Raised when a requested resource does not exist in the database."""

    def __init__(self, resource_type: str, resource_id: str | int) -> None:
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            code="RESOURCE_NOT_FOUND",
            message=f"{resource_type} with id '{resource_id}' was not found.",
        )


class ValidationError(AEGISError):
    """Raised when input fails domain-level validation (beyond Pydantic)."""

    def __init__(self, message: str) -> None:
        super().__init__(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            code="VALIDATION_ERROR",
            message=message,
        )


class MLModelNotReadyError(AEGISError):
    """Raised when a prediction is requested but no model is loaded yet."""

    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code="ML_MODEL_NOT_READY",
            message="The ML model is not loaded. Train or load a model first.",
        )


class InsufficientDataError(AEGISError):
    """Raised when there is not enough data to compute an analytics result."""

    def __init__(self, required: int, available: int) -> None:
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="INSUFFICIENT_DATA",
            message=f"At least {required} data points are required, but only {available} are available.",
        )
