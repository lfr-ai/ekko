"""Tests for the outermost ASGI middleware stack built by ``CorrelatedFastAPI``."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Never

from fastapi import status
from fastapi.testclient import TestClient
import pytest

from ekko.core.correlation_context import current_request_id
from ekko.presentation.api.middleware.access_log import ACCESS_LOGGER_NAME
from ekko.presentation.api.middleware.correlation import REQUEST_ID_HEADER
from ekko.presentation.api.middleware.cors import setup_cors
from ekko.presentation.api.middleware.security_headers import SECURITY_HEADERS
from ekko.presentation.api.middleware.stack import CorrelatedFastAPI

if TYPE_CHECKING:
    from collections.abc import Iterator

pytestmark = pytest.mark.unit

_VALID_ID = "client-id.123"


@pytest.fixture
def client() -> Iterator[TestClient]:
    """Client for a minimal app wrapped in the production middleware stack."""
    app = CorrelatedFastAPI()

    @app.get("/items/{item_id}")
    async def read_item(item_id: str) -> dict[str, str | None]:
        return {"item_id": item_id, "request_id": current_request_id()}

    @app.get("/boom", response_model=None)
    async def boom() -> Never:
        raise RuntimeError("unhandled")

    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


def test_valid_inbound_request_id_is_bound_and_echoed(client: TestClient) -> None:
    """Keep one well-formed inbound id for the handler and the response."""
    response = client.get("/items/1", headers={REQUEST_ID_HEADER: _VALID_ID})

    assert response.headers[REQUEST_ID_HEADER] == _VALID_ID
    assert response.json()["request_id"] == _VALID_ID


@pytest.mark.parametrize(
    "inbound",
    [
        "010190-1234",
        "has space",
        "x" * 129,
    ],
)
def test_unsafe_inbound_request_id_is_replaced(
    client: TestClient, inbound: str
) -> None:
    """Never echo CPR-shaped, malformed, or oversized ids."""
    response = client.get("/items/1", headers={REQUEST_ID_HEADER: inbound})

    echoed = response.headers[REQUEST_ID_HEADER]
    assert echoed != inbound
    assert response.json()["request_id"] == echoed


def test_missing_request_id_generates_one(client: TestClient) -> None:
    """Generate a UUID4 when the client sends no id."""
    response = client.get("/items/1")

    assert len(response.headers[REQUEST_ID_HEADER]) == len(
        "00000000-0000-0000-0000-000000000000"
    )


def test_security_headers_are_set_on_success(client: TestClient) -> None:
    """Apply the OWASP baseline headers to normal responses."""
    response = client.get("/items/1")

    for name, value in SECURITY_HEADERS:
        assert response.headers[name] == value


def test_unhandled_error_still_carries_request_id_and_security_headers(
    client: TestClient,
) -> None:
    """Cover 500 responses produced by Starlette's ``ServerErrorMiddleware``."""
    response = client.get("/boom", headers={REQUEST_ID_HEADER: _VALID_ID})

    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert response.headers[REQUEST_ID_HEADER] == _VALID_ID
    assert response.headers["X-Content-Type-Options"] == "nosniff"


def test_access_log_records_route_template_not_raw_path(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    """Log method, route template, status, and duration without the raw path."""
    with caplog.at_level(logging.INFO, logger=ACCESS_LOGGER_NAME):
        client.get("/items/secret-value?q=1")

    (record,) = [r for r in caplog.records if r.name == ACCESS_LOGGER_NAME]
    fields = record.__dict__
    assert fields["http_method"] == "GET"
    assert fields["http_route"] == "/items/{item_id}"
    assert fields["http_status"] == status.HTTP_200_OK
    assert fields["duration_ms"] >= 0
    assert "secret-value" not in record.getMessage()


def test_access_log_records_500_for_unhandled_error(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    """Log the failure status even when the handler raises."""
    with caplog.at_level(logging.INFO, logger=ACCESS_LOGGER_NAME):
        client.get("/boom")

    (record,) = [r for r in caplog.records if r.name == ACCESS_LOGGER_NAME]
    assert record.__dict__["http_status"] == status.HTTP_500_INTERNAL_SERVER_ERROR


@pytest.mark.parametrize(
    ("method", "origin", "allowed"),
    [
        ("POST", "http://localhost:5173", True),
        ("DELETE", "http://localhost:5173", False),
        ("POST", "https://evil.example", False),
    ],
)
def test_cors_preflight_allows_only_local_origins_and_used_methods(
    *, method: str, origin: str, allowed: bool
) -> None:
    """Answer preflights only for local frontend origins and GET/POST."""
    app = CorrelatedFastAPI()
    setup_cors(app)

    with TestClient(app) as cors_client:
        response = cors_client.options(
            "/anything",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": method,
                "Access-Control-Request-Headers": REQUEST_ID_HEADER,
            },
        )

    is_allowed = response.status_code == status.HTTP_200_OK
    assert is_allowed is allowed
    assert "access-control-allow-credentials" not in response.headers


def test_cors_exposes_request_id_to_local_origin() -> None:
    """Let browser clients read the correlation id on cross-origin responses."""
    app = CorrelatedFastAPI()
    setup_cors(app)

    @app.get("/ping")
    async def ping() -> dict[str, bool]:
        return {"ok": True}

    with TestClient(app) as cors_client:
        response = cors_client.get("/ping", headers={"Origin": "http://localhost:5173"})

    assert REQUEST_ID_HEADER in response.headers["access-control-expose-headers"]
