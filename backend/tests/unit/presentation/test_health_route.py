"""Tests for presentation health route."""

from __future__ import annotations

from typing import TYPE_CHECKING

from fastapi import FastAPI, status
from fastapi.testclient import TestClient
import pytest

from ekko.presentation.api.routes.health import router

if TYPE_CHECKING:
    from collections.abc import Iterator

pytestmark = pytest.mark.unit


@pytest.fixture
def health_app() -> FastAPI:
    """FastAPI app exposing only the health router."""
    app = FastAPI()
    app.include_router(router)
    return app


@pytest.fixture
def health_client(health_app: FastAPI) -> Iterator[TestClient]:
    """Test client for the health-only app."""
    with TestClient(health_app) as client:
        yield client


class TestHealthRoute:
    """Tests for the health route."""

    def test_health_reports_liveness_without_dependency_io(
        self, health_client: TestClient
    ) -> None:
        """Verify health reports liveness without dependency io."""
        resp = health_client.get("/health")

        assert resp.status_code == status.HTTP_200_OK
        assert resp.json() == {
            "ok": True,
            "details": {"sys_server_listening": False, "mic_server_listening": False},
        }
