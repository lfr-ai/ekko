"""Small entrypoint script used for local runs and PyInstaller builds.

This keeps the executable entrypoint separate from the web framework
module and keeps the app import path stable. The launcher is single-instance:
when the configured port already serves an instance, it reuses that instance
instead of starting a second server.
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

logger = logging.getLogger(__name__)

_WILDCARD_HOSTS = frozenset({"", "0.0.0.0", "::"})  # noqa: S104 - matched, never bound
_LOOPBACK_HOST = "127.0.0.1"
_PROBE_TIMEOUT_SECONDS = 0.5
_PROBE_INTERVAL_SECONDS = 0.25
_BROWSER_WAIT_SECONDS = 60.0


def main() -> None:
    """Launch the Ekko application entrypoint, reusing a running instance."""
    server = get_config().server
    host = _LOOPBACK_HOST if server.host in _WILDCARD_HOSTS else server.host
    url = f"http://{host}:{server.port}"
    should_open_browser = getattr(sys, "frozen", False) and server.open_browser

    if _is_listening(host=host, port=server.port):
        logger.warning("Ekko is already running at %s; reusing that instance", url)
        if should_open_browser:
            webbrowser.open(url)
        return

    if should_open_browser:
        threading.Thread(
            target=_open_browser_when_ready,
            kwargs={"url": url, "host": host, "port": server.port},
            daemon=True,
        ).start()

    uvicorn.run(
        "ekko.composition.app_factory:create_app",
        factory=True,
        host=server.host,
        port=server.port,
        reload=False,
    )


def _is_listening(*, host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=_PROBE_TIMEOUT_SECONDS):
            return True
    except OSError:
        return False


def _open_browser_when_ready(*, url: str, host: str, port: int) -> None:
    deadline = time.monotonic() + _BROWSER_WAIT_SECONDS
    while time.monotonic() < deadline:
        if _is_listening(host=host, port=port):
            webbrowser.open(url)
            return
        time.sleep(_PROBE_INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
