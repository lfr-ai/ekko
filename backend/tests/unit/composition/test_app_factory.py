"""Tests for application-factory composition helpers."""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING
from unittest.mock import patch

from fastapi import FastAPI, status
from fastapi.testclient import TestClient
import pytest

from ekko import APP_NAME
from ekko.composition.app_factory import _enable_azure_monitor, _mount_frontend

if TYPE_CHECKING:
    from pathlib import Path


@pytest.mark.unit
def test_mount_frontend_when_frozen_uses_pyinstaller_resource_directory(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Mount bundled frontend assets from PyInstaller's resource directory."""
    frontend_dir = tmp_path / "frontend"
    frontend_dir.mkdir()
    (frontend_dir / "index.html").write_text("<html>Ekko</html>", encoding="utf-8")
    app = FastAPI()

    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)

    _mount_frontend(app)
    with TestClient(app) as client:
        response = client.get("/")

    assert response.status_code == status.HTTP_200_OK
    assert response.text == "<html>Ekko</html>"


@pytest.mark.unit
def test_mount_frontend_with_configured_bundle_serves_homepage(tmp_path: Path) -> None:
    """Cover platform spec scenario: Configured frontend bundle serves the homepage."""
    (tmp_path / "index.html").write_text(
        "<html>Ekko container</html>", encoding="utf-8"
    )
    app = FastAPI()

    _mount_frontend(app, directory=tmp_path)
    with TestClient(app) as client:
        response = client.get("/")

    assert response.status_code == status.HTTP_200_OK
    assert response.text == "<html>Ekko container</html>"


@pytest.mark.unit
@pytest.mark.parametrize("connection_string", [None, ""])
def test_enable_azure_monitor_without_connection_string_skips_export(
    connection_string: str | None,
) -> None:
    """Leave telemetry export off when Application Insights is not configured."""
    with patch("azure.monitor.opentelemetry.configure_azure_monitor") as configure:
        _enable_azure_monitor(FastAPI(), connection_string)

    configure.assert_not_called()


@pytest.mark.unit
def test_enable_azure_monitor_scopes_logs_and_instruments_the_app_instance() -> None:
    """Export to Application Insights and trace this app despite the subclass."""
    app = FastAPI()
    with (
        patch("azure.monitor.opentelemetry.configure_azure_monitor") as configure,
        patch(
            "opentelemetry.instrumentation.fastapi.FastAPIInstrumentor.instrument_app"
        ) as instrument_app,
    ):
        _enable_azure_monitor(
            app, "InstrumentationKey=00000000-0000-0000-0000-000000000000"
        )

    configure.assert_called_once_with(
        connection_string="InstrumentationKey=00000000-0000-0000-0000-000000000000",
        logger_name=APP_NAME,
        instrumentation_options={"fastapi": {"enabled": False}},
    )
    instrument_app.assert_called_once_with(app)
