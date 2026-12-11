"""OpenTelemetry adapter implementing the Core ``MetricsPort``."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from ekko.core.ports.external.metrics_port import MetricsPort
from ekko.infrastructure.metrics import (
    LLM_COST,
    LLM_OPERATION_DURATION,
    LLM_TOKEN_USAGE,
)

if TYPE_CHECKING:
    from ekko.core.enums import LLMOperation

_OPERATION_ATTRIBUTE = "gen_ai.operation.name"
_USAGE_KIND_ATTRIBUTE = "gen_ai.token.type"
_ERROR_TYPE_ATTRIBUTE = "error.type"
_ERROR_TYPE = "llm_error"


@final
class OpenTelemetryMetricsAdapter(MetricsPort):
    """Record provider-neutral LLM telemetry as OpenTelemetry metrics."""

    @override
    def record_request_success(
        self,
        *,
        operation: LLMOperation,
        duration_seconds: float,
    ) -> None:
        """Record the duration of a successful LLM request."""
        LLM_OPERATION_DURATION.record(
            duration_seconds, {_OPERATION_ATTRIBUTE: operation}
        )

    @override
    def record_request_failure(
        self,
        *,
        operation: LLMOperation,
        duration_seconds: float,
    ) -> None:
        """Record the duration of a failed LLM request with an error type."""
        LLM_OPERATION_DURATION.record(
            duration_seconds,
            {_OPERATION_ATTRIBUTE: operation, _ERROR_TYPE_ATTRIBUTE: _ERROR_TYPE},
        )

    @override
    def record_token_usage(
        self,
        *,
        operation: LLMOperation,
        input_tokens: int,
        output_tokens: int,
    ) -> None:
        """Record input and output token counts for one request."""
        LLM_TOKEN_USAGE.record(
            input_tokens,
            {_OPERATION_ATTRIBUTE: operation, _USAGE_KIND_ATTRIBUTE: "input"},
        )
        LLM_TOKEN_USAGE.record(
            output_tokens,
            {_OPERATION_ATTRIBUTE: operation, _USAGE_KIND_ATTRIBUTE: "output"},
        )

    @override
    def record_cost(
        self,
        *,
        operation: LLMOperation,
        cost_usd: float,
    ) -> None:
        """Record the estimated request cost in USD."""
        LLM_COST.add(cost_usd, {_OPERATION_ATTRIBUTE: operation})
