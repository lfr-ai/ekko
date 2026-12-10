"""Integration tests for operational REST endpoints."""

from __future__ import annotations

from typing import TYPE_CHECKING

from fastapi import status
import pytest

if TYPE_CHECKING:
    from fastapi.testclient import TestClient

pytestmark = pytest.mark.integration


def test_health_reports_process_state(integration_client: TestClient) -> None:
    """Expose lightweight process liveness over REST."""
    response = integration_client.get("/health")

    assert response.status_code == status.HTTP_200_OK
    payload = response.json()
    assert isinstance(payload["ok"], bool)
    assert "details" in payload


def test_prompts_catalog_returns_bundled_prompts(
    integration_client: TestClient,
) -> None:
    """Expose the active prompt catalog without content by default."""
    response = integration_client.get("/prompts")

    assert response.status_code == status.HTTP_200_OK
    payload = response.json()
    assert payload["selector"] == "filesystem"
    assert len(payload["prompts"]) == 3
    # Content is null by default
    for prompt in payload["prompts"]:
        assert isinstance(prompt["key"], str)
        assert prompt["content"] is None


def test_prompts_catalog_with_include_content_returns_full_templates(
    integration_client: TestClient,
) -> None:
    """Include full prompt content when requested."""
    response = integration_client.get("/prompts?include_content=true")

    assert response.status_code == status.HTTP_200_OK
    payload = response.json()
    assert payload["selector"] == "filesystem"
    assert len(payload["prompts"]) == 3
    # Content is populated when included
    for prompt in payload["prompts"]:
        assert isinstance(prompt["key"], str)
        assert isinstance(prompt["content"], str)
        assert len(prompt["content"]) > 0
