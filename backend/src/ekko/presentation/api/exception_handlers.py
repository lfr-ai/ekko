"""FastAPI exception handlers: one table maps each exception to its API error."""

from __future__ import annotations

from functools import partial
from http import HTTPStatus
import logging
from typing import TYPE_CHECKING

from fastapi.exception_handlers import http_exception_handler
from fastapi.exceptions import RequestValidationError, ResponseValidationError
from pydantic import ValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import JSONResponse

from ekko.core.exceptions import (
    AudioDeviceError,
    ConfigurationError,
    EkkoError,
    LLMError,
    PIIPolicyViolationError,
    PromptError,
    STTError,
)
from ekko.presentation.api.enums import StandardErrorDetail

if TYPE_CHECKING:
    from fastapi import FastAPI
    from starlette.requests import Request
    from starlette.responses import Response

_logger = logging.getLogger(__name__)

# Starlette picks the handler of the closest class in the exception's MRO.
_EXCEPTION_ERRORS = {
    RequestValidationError: StandardErrorDetail.REQUEST_VALIDATION_FAILURE,
    ResponseValidationError: StandardErrorDetail.INTERNAL_ERROR,
    ValidationError: StandardErrorDetail.INTERNAL_ERROR,
    ConfigurationError: StandardErrorDetail.CONFIGURATION_ERROR,
    AudioDeviceError: StandardErrorDetail.AUDIO_DEVICE_UNAVAILABLE,
    STTError: StandardErrorDetail.STT_SERVICE_ERROR,
    LLMError: StandardErrorDetail.LLM_SERVICE_ERROR,
    PromptError: StandardErrorDetail.PROMPT_SERVICE_ERROR,
    PIIPolicyViolationError: StandardErrorDetail.PII_ANONYMIZER_UNAVAILABLE,
    EkkoError: StandardErrorDetail.REQUEST_NOT_PROCESSABLE,
    Exception: StandardErrorDetail.INTERNAL_ERROR,
}

# Their messages or chains may hold request input, response values, or HTTP details.
_OPAQUE_ERRORS = (
    RequestValidationError,
    ResponseValidationError,
    ValidationError,
    StarletteHTTPException,
)
# Their exception chains may hold provider payloads with transcript or prompt text.
_UNCHAINED_ERRORS = (
    LLMError,
    PromptError,
    STTError,
)


def _loggable(exc: Exception) -> Exception:
    """Copy of ``exc`` that keeps its traceback but drops sensitive text or chains."""
    if isinstance(exc, _OPAQUE_ERRORS):
        return Exception(type(exc).__name__).with_traceback(exc.__traceback__)
    if isinstance(exc, _UNCHAINED_ERRORS):
        return Exception(str(exc)).with_traceback(exc.__traceback__)
    return exc


def _log_failure(request: Request, exc: Exception, *, status_code: int) -> None:
    """Log a failed request: 5xx at ERROR with a traceback, others at WARNING without.

    Client errors are expected outcomes, so a traceback would only add noise.
    Server tracebacks suppress known sensitive exception details. Request
    validation failures log field locations and error types, never input values.

    Args:
        request (Request): Incoming HTTP request.
        exc (Exception): Exception that ended the request.
        status_code (int): HTTP status code sent to the client.
    """
    extra: dict[str, object] = {
        "method": request.method,
        "path": request.url.path,
        "status_code": status_code,
        "error": type(exc).__name__,
    }
    if isinstance(exc, RequestValidationError):
        extra["validation_errors"] = [
            f"{'.'.join(map(str, error['loc']))}:{error['type']}"
            for error in exc.errors()
        ]
    is_server_error = status_code >= HTTPStatus.INTERNAL_SERVER_ERROR
    _logger.log(
        logging.ERROR if is_server_error else logging.WARNING,
        "Request failed",
        exc_info=_loggable(exc) if is_server_error else None,
        extra=extra,
    )


async def _handle_error(
    request: Request, exc: Exception, *, error: StandardErrorDetail
) -> JSONResponse:
    """Send the mapped API error for an exception."""
    _log_failure(request, exc, status_code=error.status_code)
    return JSONResponse(status_code=error.status_code, content={"detail": error})


async def _handle_http_exception(
    request: Request, exc: StarletteHTTPException
) -> Response:
    """Send an HTTP exception exactly as FastAPI would, logging it first."""
    _log_failure(request, exc, status_code=exc.status_code)
    return await http_exception_handler(request, exc)


def register_exception_handlers(app: FastAPI) -> None:
    """Register exception handlers on the application."""
    for exc_type, error in _EXCEPTION_ERRORS.items():
        app.add_exception_handler(exc_type, partial(_handle_error, error=error))
    # Starlette types handlers for any Exception but dispatches by class.
    app.add_exception_handler(StarletteHTTPException, _handle_http_exception)  # ty: ignore[invalid-argument-type]
