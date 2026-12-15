"""FastAPI application whose outermost middleware also wraps error responses."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

import fastapi

from ekko.presentation.api.middleware.access_log import AccessLogMiddleware
from ekko.presentation.api.middleware.correlation import RequestCorrelationMiddleware
from ekko.presentation.api.middleware.security_headers import SecurityHeadersMiddleware

if TYPE_CHECKING:
    from starlette.types import ASGIApp


@final
class CorrelatedFastAPI(fastapi.FastAPI):
    """FastAPI with correlation, security headers, and access logging outermost.

    ``add_middleware`` places middleware inside Starlette's
    ``ServerErrorMiddleware``, so unhandled 500 responses would miss the request
    id and security headers. Wrapping the built stack covers every response.
    """

    @override
    def build_middleware_stack(self) -> ASGIApp:
        """Wrap the default stack in correlation, security, and access logging."""
        return RequestCorrelationMiddleware(
            SecurityHeadersMiddleware(
                AccessLogMiddleware(super().build_middleware_stack())
            )
        )
