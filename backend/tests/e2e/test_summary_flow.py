"""Composed HTTP flows with only the external provider transport simulated."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from fastapi import status
from fastapi.testclient import TestClient
from pydantic import SecretStr
import pytest

from ekko.composition import create_app
from ekko.config.base import AppConfig
from ekko.config.enums import Environment, PromptSource
from ekko.config.settings import (
    AudioSettings,
    ChatSettings,
    PromptSettings,
    ServerSettings,
)

if TYPE_CHECKING:
    from collections.abc import Iterator

    import respx

pytestmark = pytest.mark.e2e

_PROVIDER_URL = "https://provider.test/v1"


@pytest.fixture
def api_client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    """Create a test client with provider mocking support."""
    settings = AppConfig(
        environment=Environment.TEST,
        audio=AudioSettings(disabled=True),
        chat=ChatSettings(
            litellm_api_base=_PROVIDER_URL,
            litellm_api_key=SecretStr("synthetic-test-key"),
        ),
        prompts=PromptSettings(source=PromptSource.FILESYSTEM),
        server=ServerSettings(open_browser=False),
        log_to_file=False,
        _env_file=None,
    )
    monkeypatch.setenv("LITELLM_LOCAL_MODEL_COST_MAP", "True")
    monkeypatch.setattr("ekko.composition.app_factory.get_config", lambda: settings)
    with TestClient(create_app(), raise_server_exceptions=False) as client:
        yield client


def test_summary_flow_redacts_pii_before_provider_http_request(
    api_client: TestClient, respx_mock: respx.Router
) -> None:
    """Redact PII before making requests to the LLM provider."""
    provider = respx_mock.post(f"{_PROVIDER_URL}/chat/completions").respond(
        status.HTTP_200_OK,
        json={
            "id": "synthetic-completion",
            "object": "chat.completion",
            "created": 0,
            "model": "gpt-4o-mini",
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": "A follow-up was agreed.",
                    },
                    "finish_reason": "stop",
                }
            ],
        },
    )

    assert api_client.get("/health").json()["ok"] is True
    catalog = api_client.get("/prompts?include_content=true").json()
    assert catalog["selector"] == "filesystem"
    assert any(
        prompt["key"] == "summary_chunks" and prompt["content"]
        for prompt in catalog["prompts"]
    )

    response = api_client.post(
        "/summarize",
        json={"chunks": ["Contact alice@example.com.", "Arrange a follow-up."]},
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"summary": "A follow-up was agreed."}

    assert provider.call_count == 1
    outgoing = json.loads(provider.calls.last.request.content)
    assert "alice@example.com" not in json.dumps(outgoing)
    assert "[EMAIL-REDACTED]" in outgoing["messages"][1]["content"]
    assert "Arrange a follow-up." in outgoing["messages"][1]["content"]


def test_summary_flow_returns_safe_error_when_provider_rejects_request(
    api_client: TestClient, respx_mock: respx.Router
) -> None:
    """Provider rejection yields the generic LLM error."""
    provider = respx_mock.post(f"{_PROVIDER_URL}/chat/completions").respond(
        status.HTTP_401_UNAUTHORIZED,
        json={
            "error": {
                "message": "synthetic-private-provider-detail",
                "type": "authentication_error",
            }
        },
    )

    response = api_client.post(
        "/summarize", json={"chunks": ["A synthetic transcript."]}
    )

    assert provider.called
    assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
    assert response.json() == {"detail": "LLM service error"}
    assert "synthetic-private-provider-detail" not in response.text
