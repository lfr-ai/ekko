"""HTTP server and frontend bundle settings (``EKKO_SERVER__*``)."""

from pathlib import Path

from ekko.config.settings._shared import NestedSettings
from ekko.config.types import Port

_DEFAULT_PORT = 8000


class ServerSettings(NestedSettings):
    """HTTP binding, launcher behavior, and optional frontend bundle."""

    host: str = "127.0.0.1"
    port: Port = _DEFAULT_PORT
    open_browser: bool = True
    frontend_directory: Path | None = None
