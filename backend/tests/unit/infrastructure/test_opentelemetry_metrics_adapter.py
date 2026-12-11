"""Tests for OpenTelemetry GenAI semantic-convention attributes on LLM metrics."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from ekko.core.enums import LLMOperation
from ekko.infrastructure.telemetry import opentelemetry_metrics_adapter
from ekko.infrastructure.telemetry.opentelemetry_metrics_adapter import (
    OpenTelemetryMetricsAdapter,
)


@pytest.mark.unit
def test_token_usage_records_input_and_output_token_types(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Tag token counts with the GenAI ``gen_ai.token.type`` values."""
    histogram = MagicMock()
    monkeypatch.setattr(opentelemetry_metrics_adapter, "LLM_TOKEN_USAGE", histogram)

    OpenTelemetryMetricsAdapter().record_token_usage(
        operation=LLMOperation.CHAT, input_tokens=3, output_tokens=5
    )

    assert [call.args for call in histogram.record.call_args_list] == [
        (3, {"gen_ai.operation.name": "chat", "gen_ai.token.type": "input"}),
        (5, {"gen_ai.operation.name": "chat", "gen_ai.token.type": "output"}),
    ]


@pytest.mark.unit
def test_request_failure_records_error_type(monkeypatch: pytest.MonkeyPatch) -> None:
    """Tag failed request durations with the ``error.type`` attribute."""
    histogram = MagicMock()
    monkeypatch.setattr(
        opentelemetry_metrics_adapter, "LLM_OPERATION_DURATION", histogram
    )

    OpenTelemetryMetricsAdapter().record_request_failure(
        operation=LLMOperation.CHAT, duration_seconds=0.5
    )

    histogram.record.assert_called_once_with(
        0.5, {"gen_ai.operation.name": "chat", "error.type": "LLMError"}
    )
