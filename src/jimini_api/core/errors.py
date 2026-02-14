from __future__ import annotations

from dataclasses import dataclass


@dataclass
class AppError(Exception):
    code: str
    message: str
    status_code: int
    details: list[dict[str, str]] | None = None


class AuthenticationError(AppError):
    def __init__(self) -> None:
        super().__init__(
            code="UNAUTHORIZED",
            message="Missing or invalid API key",
            status_code=401,
            details=None,
        )


class RequestValidationError(AppError):
    def __init__(self, details: list[dict[str, str]]) -> None:
        super().__init__(
            code="VALIDATION_ERROR",
            message="Request validation failed",
            status_code=400,
            details=details,
        )


class DuplicateEncounterError(AppError):
    def __init__(self) -> None:
        super().__init__(
            code="DUPLICATE_ENCOUNTER",
            message="Encounter already exists for patient/provider/date/type",
            status_code=409,
            details=None,
        )


class ResourceNotFoundError(AppError):
    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__(
            code="NOT_FOUND",
            message=message,
            status_code=404,
            details=None,
        )


class InternalServerError(AppError):
    def __init__(self) -> None:
        super().__init__(
            code="INTERNAL_ERROR",
            message="Unexpected server error",
            status_code=500,
            details=None,
        )
