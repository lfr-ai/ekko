"""OpenTelemetry adapter implementing the Core ``MetricsPort``."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from opentelemetry.semconv._incubating.attributes.gen_ai_attributes import (
    GEN_AI_OPERATION_NAME,
    GEN_AI_TOKEN_TYPE,
)
from opentelemetry.semconv.attributes.error_attributes import ERROR_TYPE

from ekko.core.exceptions import LLMError
from ekko.core.ports.external.metrics_port import MetricsPort
from ekko.infrastructure.telemetry.instruments import (
    LLM_COST,
    LLM_OPERATION_DURATION,
    LLM_TOKEN_USAGE,
)

if TYPE_CHECKING:
    from ekko.core.enums import LLMOperation

# The chat client raises ``LLMError`` for every failed request.
_ERROR_TYPE = LLMError.__name__
# ``gen_ai.token.type`` values from the OpenTelemetry GenAI semantic conventions.
_USAGE_INPUT = "input"
_USAGE_OUTPUT = "output"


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
            duration_seconds, {GEN_AI_OPERATION_NAME: operation}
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
            {GEN_AI_OPERATION_NAME: operation, ERROR_TYPE: _ERROR_TYPE},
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
            {
                GEN_AI_OPERATION_NAME: operation,
                GEN_AI_TOKEN_TYPE: _USAGE_INPUT,
            },
        )
        LLM_TOKEN_USAGE.record(
            output_tokens,
            {
                GEN_AI_OPERATION_NAME: operation,
                GEN_AI_TOKEN_TYPE: _USAGE_OUTPUT,
            },
        )

    @override
    def record_cost(
        self,
        *,
        operation: LLMOperation,
        cost_usd: float,
    ) -> None:
        """Record the estimated request cost in USD."""
        LLM_COST.add(cost_usd, {GEN_AI_OPERATION_NAME: operation})
