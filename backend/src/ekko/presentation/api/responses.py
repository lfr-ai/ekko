"""OpenAPI response builders and shared HTTP error contracts."""

from __future__ import annotations

from collections import defaultdict
from http import HTTPStatus
from typing import TYPE_CHECKING, Annotated, Final

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

from ekko.presentation.api.enums import StandardErrorDetail

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ekko.core.types import BaseDict

# A route's or router's 'responses=' argument, keyed by HTTP status.
type ResponseMap = dict[int | str, BaseDict]

_MIME_JSON = "application/json"
# Errors any route can produce regardless of its dependencies (body limit,
# validation, unhandled failures); documented app-wide.
_GLOBAL_ERRORS = (
    StandardErrorDetail.CONTENT_TOO_LARGE,
    StandardErrorDetail.REQUEST_VALIDATION_FAILURE,
    StandardErrorDetail.INTERNAL_ERROR,
    StandardErrorDetail.RESPONSE_VALIDATION_FAILURE,
)
# The body-limit middleware rejects oversized requests before routing, as text/plain.
_PLAIN_TEXT_STATUS = HTTPStatus.CONTENT_TOO_LARGE
_MIME_TEXT = "text/plain"


class _ErrorResponse(BaseModel):
    """Standardized error response."""

    model_config = ConfigDict(frozen=True)

    detail: Annotated[str, Field(description="Human-readable error detail")]


def api_error(
    detail: StandardErrorDetail, *, headers: Mapping[str, str] | None = None
) -> HTTPException:
    """Build the HTTP exception that sends ``detail`` with its mapped status."""
    return HTTPException(status_code=detail.status_code, detail=detail, headers=headers)


def _build_error_response(
    status_code: HTTPStatus, details: tuple[StandardErrorDetail, ...]
) -> BaseDict:
    """Build one OpenAPI error response with a named example per detail."""
    content: BaseDict = {
        _MIME_JSON: {
            "examples": {
                detail.name: {"value": {"detail": detail.value}} for detail in details
            }
        }
    }
    if status_code is _PLAIN_TEXT_STATUS:
        content[_MIME_TEXT] = {
            "schema": {"type": "string"},
            "example": status_code.phrase,
        }
    return {
        "description": status_code.phrase,
        "model": _ErrorResponse,
        "content": content,
    }


def error_responses(*errors: StandardErrorDetail) -> ResponseMap:
    """Build a route's OpenAPI ``responses=`` map for ``errors``, grouped by HTTP status.

    A route-level status replaces the app-level response with the same status,
    so global errors sharing that status are listed first to keep them documented.
    """
    grouped: defaultdict[HTTPStatus, list[StandardErrorDetail]] = defaultdict(list)
    for error in errors:
        grouped[error.status_code].append(error)

    responses: ResponseMap = {}
    for status_code, details in sorted(grouped.items()):
        shared = [error for error in _GLOBAL_ERRORS if error.status_code == status_code]
        unique_details = tuple(dict.fromkeys([*shared, *details]))
        responses[status_code] = _build_error_response(status_code, unique_details)
    return responses


GLOBAL_ERROR_RESPONSES: Final[ResponseMap] = error_responses(*_GLOBAL_ERRORS)
