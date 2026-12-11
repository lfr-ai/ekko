"""Correlation middleware that binds and echoes ``X-Request-ID``.

Pure ASGI (not ``BaseHTTPMiddleware``) so the bound context variable reliably
propagates into downstream handlers, for both HTTP and WebSocket scopes.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final

from starlette.datastructures import Headers, MutableHeaders

from ekko.core.correlation_context import bound_request_id, resolve_request_id
from ekko.presentation.api.enums import ASGIMessageType, ASGIScopeType

if TYPE_CHECKING:
    from starlette.types import ASGIApp, Message, Receive, Scope, Send

REQUEST_ID_HEADER: Final[str] = "X-Request-ID"

_CORRELATED_SCOPES = frozenset(ASGIScopeType)


@final
class RequestCorrelationMiddleware:
    """Bind a request id per HTTP or WebSocket scope and echo it on responses.

    One valid inbound ``X-Request-ID`` is kept; missing, repeated, oversized, or
    malformed values are replaced with a UUID4, never echoed or logged.
    """

    def __init__(self, app: ASGIApp, /):
        """Wrap the downstream ASGI application.

        Args:
            app (ASGIApp): Downstream ASGI application.
        """
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Run the downstream app with the request id bound to the context.

        Args:
            scope (Scope): ASGI connection scope.
            receive (Receive): ASGI receive channel.
            send (Send): ASGI send channel.
        """
        if scope["type"] not in _CORRELATED_SCOPES:
            await self._app(scope, receive, send)
            return

        request_id = resolve_request_id(
            values=Headers(scope=scope).getlist(REQUEST_ID_HEADER)
        )

        async def send_with_request_id(message: Message) -> None:
            if message["type"] == ASGIMessageType.HTTP_RESPONSE_START:
                message.setdefault("headers", [])
                MutableHeaders(scope=message)[REQUEST_ID_HEADER] = request_id
            await send(message)

        with bound_request_id(request_id=request_id):
            await self._app(scope, receive, send_with_request_id)
