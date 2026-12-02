"""Domain and HTTP exception handling."""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

logger = logging.getLogger(__name__)


class SentinelError(Exception):
    """Base application exception."""

    def __init__(self, message: str, *, code: str = "application_error", status_code: int = status.HTTP_400_BAD_REQUEST) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


class AuthenticationError(SentinelError):
    """Raised when authentication fails."""

    def __init__(self, message: str = "Invalid authentication credentials") -> None:
        super().__init__(message, code="authentication_error", status_code=status.HTTP_401_UNAUTHORIZED)


class AuthorizationError(SentinelError):
    """Raised when a user lacks permissions."""

    def __init__(self, message: str = "Insufficient permissions") -> None:
        super().__init__(message, code="authorization_error", status_code=status.HTTP_403_FORBIDDEN)


class NotFoundError(SentinelError):
    """Raised when a resource cannot be located."""

    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__(message, code="not_found", status_code=status.HTTP_404_NOT_FOUND)


class ConflictError(SentinelError):
    """Raised when a resource already exists."""

    def __init__(self, message: str = "Resource already exists") -> None:
        super().__init__(message, code="conflict", status_code=status.HTTP_409_CONFLICT)


class BusinessRuleError(SentinelError):
    """Raised when a business rule is violated."""

    def __init__(self, message: str = "Business rule violation") -> None:
        super().__init__(message, code="business_rule_violation", status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)


def register_exception_handlers(app: FastAPI) -> None:
    """Attach global exception handlers to the FastAPI application."""

    @app.exception_handler(SentinelError)
    async def handle_sentinel_error(request: Request, exc: SentinelError) -> JSONResponse:
        logger.warning("application_error", extra={"path": request.url.path, "code": exc.code, "error_message": exc.message})
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.message, "code": exc.code})

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        logger.info("validation_error", extra={"path": request.url.path, "errors": exc.errors()})
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"detail": "Validation error", "errors": exc.errors(), "code": "validation_error"},
        )

    @app.exception_handler(SQLAlchemyError)
    async def handle_database_error(request: Request, exc: SQLAlchemyError) -> JSONResponse:
        logger.exception("database_error", extra={"path": request.url.path})
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Database operation failed", "code": "database_error"},
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled_error", extra={"path": request.url.path})
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal server error", "code": "internal_server_error"},
        )
