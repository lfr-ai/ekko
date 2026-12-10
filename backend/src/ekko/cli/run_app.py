"""Small entrypoint script used for local runs and PyInstaller builds.

This keeps the executable entrypoint separate from the web framework
module and keeps the app import path stable.
"""

from __future__ import annotations

import sys
import webbrowser

import uvicorn

from ekko.config.base import get_config


def main() -> None:
    """Launch the Ekko application entrypoint."""
    frozen = getattr(sys, "frozen", False)
    server = get_config().server

    if frozen and server.open_browser:
        webbrowser.open(f"http://{server.host}:{server.port}")

    uvicorn.run(
        "ekko.composition.app_factory:create_app",
        factory=True,
        host=server.host,
        port=server.port,
        reload=False,
    )


if __name__ == "__main__":
    main()
