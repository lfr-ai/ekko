"""Tests for presentation health route."""

from __future__ import annotations

from fastapi import FastAPI, status
from fastapi.testclient import TestClient
import pytest

from ekko.presentation.api.routes.health import router

pytestmark = pytest.mark.unit


@pytest.fixture
def health_app():
    app = FastAPI()
    app.include_router(router)
    return app


@pytest.fixture
def health_client(health_app):
    with TestClient(health_app) as client:
        yield client


class TestHealthRoute:
    def test_health_reports_liveness_without_dependency_io(self, health_client) -> None:
        resp = health_client.get("/health")

        assert resp.status_code == status.HTTP_200_OK
        assert resp.json() == {
            "ok": True,
            "details": {"sys_server_listening": False, "mic_server_listening": False},
        }
