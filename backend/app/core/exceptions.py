"""Custom exceptions and exception handlers."""
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError
import structlog

logger = structlog.get_logger()


class PolicyTimeException(Exception):
    """Base exception for PolicyTime."""
    def __init__(self, message: str, details: dict = None):
        self.message = message
        self.details = details or {}
        super().__init__(message)


class NotFoundError(PolicyTimeException):
    """Resource not found."""
    pass


class ValidationError(PolicyTimeException):
    """Validation error."""
    pass


class PermissionError(PolicyTimeException):
    """Permission denied."""
    pass


class ConflictError(PolicyTimeException):
    """Resource conflict."""
    pass


class BusinessLogicError(PolicyTimeException):
    """Business logic violation."""
    pass


def register_exception_handlers(app: FastAPI) -> None:
    """Register custom exception handlers."""

    @app.exception_handler(PolicyTimeException)
    async def policytime_exception_handler(request: Request, exc: PolicyTimeException):
        logger.warning("PolicyTime exception", message=exc.message, details=exc.details, path=request.url.path)
        status_code = 400
        if isinstance(exc, NotFoundError):
            status_code = 404
        elif isinstance(exc, PermissionError):
            status_code = 403
        elif isinstance(exc, ConflictError):
            status_code = 409

        return JSONResponse(
            status_code=status_code,
            content={
                "error": exc.__class__.__name__,
                "message": exc.message,
                "details": exc.details,
            },
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        logger.warning("HTTP exception", status_code=exc.status_code, detail=exc.detail, path=request.url.path)
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": "HTTPException",
                "message": exc.detail,
                "details": {},
            },
        )

    @app.exception_handler(ValidationError)
    async def validation_exception_handler(request: Request, exc: ValidationError):
        # Pydantic's ValidationError has errors() method; our custom ValidationError (PolicyTimeException) does not
        errors = exc.errors() if hasattr(exc, "errors") else [{"msg": str(exc)}]
        logger.warning("Validation error", errors=errors, path=request.url.path)
        return JSONResponse(
            status_code=422,
            content={
                "error": "ValidationError",
                "message": "Invalid request data",
                "details": {"errors": errors},
            },
        )

    @app.exception_handler(IntegrityError)
    async def integrity_exception_handler(request: Request, exc: IntegrityError):
        logger.warning("Database integrity error", error=str(exc), path=request.url.path)
        return JSONResponse(
            status_code=409,
            content={
                "error": "IntegrityError",
                "message": "Database constraint violation",
                "details": {},
            },
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        logger.error("Unhandled exception", error=str(exc), path=request.url.path, exc_info=True)
        return JSONResponse(
            status_code=500,
            content={
                "error": "InternalServerError",
                "message": "An unexpected error occurred",
                "details": {},
            },
        )