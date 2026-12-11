"""Structured access-log middleware."""

from __future__ import annotations

from http import HTTPMethod, HTTPStatus
import logging
import time
from typing import TYPE_CHECKING, Final, final

from starlette.routing import Mount, Route

from ekko.presentation.api.enums import APIRoute, ASGIMessageType, ASGIScopeType

if TYPE_CHECKING:
    from starlette.types import ASGIApp, Message, Receive, Scope, Send

ACCESS_LOGGER_NAME: Final[str] = "ekko.access"

_ACCESS_LOGGER = logging.getLogger(ACCESS_LOGGER_NAME)
_HEALTH_PATHS = frozenset({APIRoute.HEALTH, APIRoute.READINESS})
_MILLISECONDS_PER_SECOND = 1000
_DURATION_DIGITS = 1
# OpenTelemetry's placeholder for HTTP methods outside the known set.
_OTHER_METHOD = "_OTHER"


@final
class AccessLogMiddleware:
    """Emit one structured record per HTTP request on ``ekko.access``.

    Records hold the method, route template, status, and duration. Raw paths,
    query strings, headers, bodies, and client addresses are never logged.
    Health probes log at ``DEBUG``; other requests at ``INFO``.
    """

    def __init__(self, app: ASGIApp, /):
        """Wrap the downstream ASGI application.

        Args:
            app (ASGIApp): Downstream ASGI application.
        """
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Run the downstream app, then log its outcome; exceptions propagate.

        Args:
            scope (Scope): ASGI connection scope.
            receive (Receive): ASGI receive channel.
            send (Send): ASGI send channel.
        """
        if scope["type"] != ASGIScopeType.HTTP:
            await self._app(scope, receive, send)
            return

        started = time.perf_counter()
        # Servers answer 500 when the app fails before starting a response.
        status = HTTPStatus.INTERNAL_SERVER_ERROR.value

        async def send_with_status(message: Message) -> None:
            nonlocal status
            if message["type"] == ASGIMessageType.HTTP_RESPONSE_START:
                status = message["status"]
            await send(message)

        try:
            await self._app(scope, receive, send_with_status)
        finally:
            _log_access(scope=scope, status=status, started=started)


def _route_template(scope: Scope) -> str | None:
    route = scope.get("route")
    return route.path_format if isinstance(route, (Route, Mount)) else None


def _log_access(*, scope: Scope, status: int, started: float) -> None:
    method: str = scope["method"]
    duration_ms = (time.perf_counter() - started) * _MILLISECONDS_PER_SECOND
    is_health_probe = scope.get("path") in _HEALTH_PATHS
    _ACCESS_LOGGER.log(
        logging.DEBUG if is_health_probe else logging.INFO,
        "HTTP request completed",
        extra={
            "http_method": method if method in HTTPMethod else _OTHER_METHOD,
            "http_route": _route_template(scope),
            "http_status": status,
            "duration_ms": round(duration_ms, _DURATION_DIGITS),
        },
    )
