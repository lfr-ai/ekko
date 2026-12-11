"""Integration tests for canonical REST command endpoints."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from fastapi import status
from fastapi.testclient import TestClient
import pytest

import ekko.composition.app_factory as app_factory_module

if TYPE_CHECKING:
    from fastapi import FastAPI

    from ekko.core.enums import StreamCommand

pytestmark = pytest.mark.integration


@dataclass(kw_only=True, slots=True)
class _FakeStreamController:
    """Stream controller test double for composed API tests."""

    commands: list[StreamCommand] = field(default_factory=list)
    device_check_calls: int = 0

    async def device_check(self) -> None:
        self.device_check_calls += 1

    async def send_command(self, cmd: StreamCommand) -> str:
        self.commands.append(cmd)
        return cmd

    async def stop(self) -> None:
        """Complete the application-owned controller lifecycle."""


def test_pii_anonymization_uses_rest(integration_client: TestClient) -> None:
    """Redact sensitive text through the canonical REST API."""
    response = integration_client.post(
        "/pii/anonymize",
        json={"text": "Contact integration-test@example.com"},
    )

    assert response.status_code == status.HTTP_200_OK
    payload = response.json()
    assert payload["pii_found"] is True
    assert payload["match_count"] == 1
    assert "integration-test@example.com" not in payload["anonymized_text"]


def test_oversized_request_body_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    """Reject declared and streamed body overflow with 413 before routing."""
    monkeypatch.setattr(app_factory_module, "_MAX_REQUEST_BODY_BYTES", 32)
    with TestClient(app_factory_module.create_app()) as client:
        declared = client.post(
            "/pii/anonymize",
            headers={"Content-Type": "application/json", "Content-Length": "33"},
        )
        streamed = client.post(
            "/pii/anonymize",
            headers={"Content-Type": "application/json"},
            content=iter([b"{", b"x" * 40]),
        )

    assert declared.status_code == status.HTTP_413_CONTENT_TOO_LARGE
    assert streamed.status_code == status.HTTP_413_CONTENT_TOO_LARGE


def test_stream_commands_use_rest(
    integration_app: FastAPI, integration_client: TestClient
) -> None:
    """Start and pause audio through canonical REST commands."""
    controller = _FakeStreamController()
    integration_app.state.controller = controller

    start_response = integration_client.post("/stream/start")
    pause_response = integration_client.post("/stream/pause")

    assert start_response.status_code == status.HTTP_200_OK
    assert pause_response.status_code == status.HTTP_200_OK
    assert controller.device_check_calls == 1
    assert controller.commands == ["start_stream", "pause_stream"]


def test_retired_api_contracts_are_absent(integration_client: TestClient) -> None:
    """Keep removed compatibility endpoints out of the composed app."""
    assert (
        integration_client.post("/start_stream").status_code
        == status.HTTP_404_NOT_FOUND
    )
    assert (
        integration_client.post("/pause_stream").status_code
        == status.HTTP_404_NOT_FOUND
    )
    assert (
        integration_client.post("/graphql/graphql").status_code
        == status.HTTP_404_NOT_FOUND
    )
