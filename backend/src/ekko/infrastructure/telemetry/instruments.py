"""OpenTelemetry metric instruments for EKKO.

Instruments are created through the OpenTelemetry API meter. They are no-ops
until a meter provider is installed (the Azure Monitor distro installs one when
``APPLICATIONINSIGHTS_CONNECTION_STRING`` is set), so importing this module never
starts an exporter or exposes an endpoint.
"""

from __future__ import annotations

from typing import Final

from opentelemetry import metrics

_METER = metrics.get_meter("ekko")

# GenAI semantic conventions: https://opentelemetry.io/docs/specs/semconv/gen-ai/gen-ai-metrics/
LLM_OPERATION_DURATION: Final[metrics.Histogram] = _METER.create_histogram(
    "gen_ai.client.operation.duration",
    unit="s",
    description="Duration of LLM completion requests.",
)

LLM_TOKEN_USAGE: Final[metrics.Histogram] = _METER.create_histogram(
    "gen_ai.client.token.usage",
    unit="{token}",
    description="Tokens used per LLM completion request.",
)

LLM_COST: Final[metrics.Counter] = _METER.create_counter(
    "ekko.llm.cost",
    unit="USD",
    description="Estimated LLM request cost when cost tracking is enabled.",
)

AUDIO_STREAMS_ACTIVE: Final[metrics.UpDownCounter] = _METER.create_up_down_counter(
    "ekko.audio.streams.active",
    unit="{stream}",
    description="Currently active audio capture streams.",
)
