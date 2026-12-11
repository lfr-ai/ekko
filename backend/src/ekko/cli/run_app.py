"""Small entrypoint script used for local runs and PyInstaller builds.

This keeps the executable entrypoint separate from the web framework
module and keeps the app import path stable. The launcher is single-instance:
it claims the configured port before loading the app, so a second launch
(even one racing a slow first start) reuses the running instance instead of
starting another server.
"""

from __future__ import annotations

import logging
import socket
import sys
import threading
import time
import webbrowser

import uvicorn

from ekko.config.base import get_config

_logger = logging.getLogger(__name__)

_APP_FACTORY = "ekko.composition.app_factory:create_app"
_WILDCARD_HOSTS = frozenset({"", "0.0.0.0", "::"})  # noqa: S104 - matched, never bound
_LOOPBACK_HOST = "127.0.0.1"
_PROBE_TIMEOUT_SECONDS = 0.5
_STARTED_POLL_SECONDS = 0.25
_BROWSER_WAIT_SECONDS = 120.0


def main() -> None:
    """Launch the Ekko application entrypoint, reusing a running instance."""
    settings = get_config().server
    browse_host = _LOOPBACK_HOST if settings.host in _WILDCARD_HOSTS else settings.host
    url = f"http://{browse_host}:{settings.port}"
    should_open_browser = getattr(sys, "frozen", False) and settings.open_browser

    try:
        listener = _claim_port(host=settings.host, port=settings.port)
    except OSError:
        if not _is_listening(host=browse_host, port=settings.port):
            raise
        # Logging is unconfigured here, so only WARNING+ reaches stderr.
        _logger.warning("Ekko is already running; reusing it", extra={"url": url})
        if should_open_browser:
            webbrowser.open(url)
        return

    server = uvicorn.Server(
        uvicorn.Config(
            _APP_FACTORY, factory=True, host=settings.host, port=settings.port
        )
    )
    if should_open_browser:
        threading.Thread(
            target=_open_browser_when_started,
            kwargs={"server": server, "url": url},
            daemon=True,
        ).start()
    server.run(sockets=[listener])


def _claim_port(*, host: str, port: int) -> socket.socket:
    """Bind and listen so no other process can serve the port.

    Windows lets a ``SO_REUSEADDR`` socket (as uvicorn creates) share a bound
    port, so the claim uses ``SO_EXCLUSIVEADDRUSE`` there. Listening at once
    lets a racing second launch detect this instance while it is still starting.
    """
    family = socket.AF_INET6 if ":" in host else socket.AF_INET
    listener = socket.socket(family, socket.SOCK_STREAM)
    exclusive_option = getattr(socket, "SO_EXCLUSIVEADDRUSE", None)
    if exclusive_option is None:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    else:
        listener.setsockopt(socket.SOL_SOCKET, exclusive_option, 1)
    try:
        listener.bind((host, port))
        listener.listen()
    except OSError:
        listener.close()
        raise
    return listener


def _is_listening(*, host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=_PROBE_TIMEOUT_SECONDS):
            return True
    except OSError:
        return False


def _open_browser_when_started(*, server: uvicorn.Server, url: str) -> None:
    deadline = time.monotonic() + _BROWSER_WAIT_SECONDS
    while time.monotonic() < deadline and not server.should_exit:
        if server.started:
            webbrowser.open(url)
            return
        time.sleep(_STARTED_POLL_SECONDS)


if __name__ == "__main__":
    main()
