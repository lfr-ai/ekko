"""Security headers middleware."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final

from starlette.datastructures import MutableHeaders

from ekko.presentation.api.enums import ASGIMessageType, ASGIScopeType

if TYPE_CHECKING:
    from starlette.types import ASGIApp, Message, Receive, Scope, Send

# OWASP baseline. The CSP allows the bundled SPA plus the Swagger UI/ReDoc CDN.
# Browsers ignore HSTS over plain HTTP, so local runs are unaffected.
SECURITY_HEADERS: Final[tuple[tuple[str, str], ...]] = (
    (
        "Content-Security-Policy",
        (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "style-src 'self' https://cdn.jsdelivr.net; "
            "img-src 'self' https://fastapi.tiangolo.com data:; "
            "frame-ancestors 'none'"
        ),
    ),
    ("Permissions-Policy", "camera=(), microphone=(), geolocation=()"),
    ("Referrer-Policy", "strict-origin-when-cross-origin"),
    ("Strict-Transport-Security", "max-age=31536000"),
    ("X-Content-Type-Options", "nosniff"),
    ("X-Frame-Options", "DENY"),
)


@final
class SecurityHeadersMiddleware:
    """Add ``SECURITY_HEADERS`` to every HTTP response unless a route set them."""

    def __init__(self, app: ASGIApp, /):
        """Wrap the downstream ASGI application.

        Args:
            app (ASGIApp): Downstream ASGI application.
        """
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Run the downstream app and add missing headers to its response.

        Args:
            scope (Scope): ASGI connection scope.
            receive (Receive): ASGI receive channel.
            send (Send): ASGI send channel.
        """
        if scope["type"] != ASGIScopeType.HTTP:
            await self._app(scope, receive, send)
            return

        async def send_with_headers(message: Message) -> None:
            if message["type"] == ASGIMessageType.HTTP_RESPONSE_START:
                message.setdefault("headers", [])
                headers = MutableHeaders(scope=message)
                for name, value in SECURITY_HEADERS:
                    headers.setdefault(name, value)
            await send(message)

        await self._app(scope, receive, send_with_headers)
