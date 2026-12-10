"""Application factory that wires the FastAPI app with routers and lifespan."""

from __future__ import annotations

import logging
from pathlib import Path
import sys
from typing import TYPE_CHECKING

from opentelemetry import trace
from starlette.staticfiles import StaticFiles

from ekko import APP_NAME, __version__
from ekko.ai.pii.patterns import PII_PATTERNS
from ekko.composition.container import Container
from ekko.composition.lifespan import create_lifespan
from ekko.config.base import get_config
from ekko.config.enums import LogFormat
from ekko.config.openapi_config import (
    OPENAPI_CONTACT,
    OPENAPI_DESCRIPTION,
    OPENAPI_LICENSE,
    OPENAPI_SERVERS,
    OPENAPI_TITLE,
)
from ekko.core.correlation_context import current_request_id
from ekko.infrastructure.logging import (
    ContextInjectingFilter,
    JsonFormatter,
    TextFormatter,
    configure_logging,
    resolve_process_log_filename,
)
from ekko.presentation.api.enums import APIRoute, APITag
from ekko.presentation.api.exception_handlers import register_exception_handlers
from ekko.presentation.api.middleware.cors import setup_cors
from ekko.presentation.api.middleware.stack import CorrelatedFastAPI
from ekko.presentation.api.responses import GLOBAL_ERROR_RESPONSES
from ekko.presentation.api.routes.health import router as health_router
from ekko.presentation.api.routes.pii import router as pii_router
from ekko.presentation.api.routes.prompts import router as prompts_router
from ekko.presentation.api.routes.stream import router as stream_router
from ekko.presentation.api.routes.summarize import router as summarize_router
from ekko.presentation.api.routes.transcript import router as transcript_router

if TYPE_CHECKING:
    import fastapi

_logger = logging.getLogger(__name__)

# Third-party loggers forced to WARNING so their internals do not flood output.
_NOISY_LOGGERS = (
    "httpcore",
    "httpx",
    "hpack",
    "websockets",
    "watchfiles",
    "openai",
    "LiteLLM",
    "litellm",
    "azure.core.pipeline.policies.http_logging_policy",
    "azure.identity",
    "azure.monitor.opentelemetry",
    "langfuse",
)
_REQUEST_ID_FIELD = "request_id"
_TRACE_ID_FIELD = "trace_id"
_CONTEXT_FIELD_ORDER = (_REQUEST_ID_FIELD, _TRACE_ID_FIELD)
_CPR_LOG_PATTERN = next(pattern for pattern in PII_PATTERNS if pattern.name == "cpr")


def _redact_log_cpr(text: str) -> str:
    """Mask CPR numbers without logging or altering other numeric metadata."""
    return _CPR_LOG_PATTERN.pattern.sub(_CPR_LOG_PATTERN.replacement, text)


def _current_trace_id() -> str | None:
    """Hex trace id of the active OpenTelemetry span, or `None` without one."""
    span_context = trace.get_current_span().get_span_context()
    return (
        trace.format_trace_id(span_context.trace_id) if span_context.is_valid else None
    )


def _build_log_formatter(log_format: LogFormat) -> logging.Formatter:
    """CPR-redacting formatter for the configured output format."""
    if log_format is LogFormat.JSON:
        return JsonFormatter(redact=_redact_log_cpr)
    return TextFormatter(
        redact=_redact_log_cpr, prioritized_fields=_CONTEXT_FIELD_ORDER
    )


_CONTEXT_FIELD_PROVIDERS = (
    (_REQUEST_ID_FIELD, current_request_id),
    (_TRACE_ID_FIELD, _current_trace_id),
)


# ── Middleware wiring ────────────────────────────────────────


def _register_middleware(app: fastapi.FastAPI) -> None:
    """Register exception handlers and CORS.

    Correlation, security headers, and access logging wrap the whole stack via
    `CorrelatedFastAPI` so they also cover unhandled 500 responses.
    """
    register_exception_handlers(app)
    setup_cors(app)


def _mount_frontend(app: fastapi.FastAPI, *, directory: Path | None = None) -> None:
    """Serve the web UI without shadowing API routes registered earlier."""
    if directory is None and getattr(sys, "frozen", False):
        directory = (
            Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent)) / "frontend"
        )
        if not directory.is_dir():
            _logger.warning(
                "Frontend bundle missing", extra={"frontend_dir": str(directory)}
            )
            return

    if directory is None:
        return

    app.mount("/", StaticFiles(directory=directory, html=True), name="frontend")


def _enable_azure_monitor(app: fastapi.FastAPI, connection_string: str | None) -> None:
    """Export traces, metrics, and `ekko` logs to Application Insights when configured.

    The distro's global FastAPI patch cannot reach the `CorrelatedFastAPI`
    subclass, so the app instance is instrumented explicitly instead.
    """
    if not connection_string:
        return
    # Deferred: the exporters are heavy and only load when telemetry is enabled.
    from azure.monitor.opentelemetry import configure_azure_monitor  # noqa: PLC0415
    from opentelemetry.instrumentation.fastapi import (  # noqa: PLC0415
        FastAPIInstrumentor,
    )

    configure_azure_monitor(
        connection_string=connection_string,
        logger_name=APP_NAME,
        instrumentation_options={"fastapi": {"enabled": False}},
    )
    FastAPIInstrumentor.instrument_app(app)
    _logger.info("Azure Monitor telemetry enabled")


# ── Router registration ──────────────────────────────────────


def _register_routers(app: fastapi.FastAPI) -> None:
    """Register all API routers on the application."""
    app.include_router(health_router)
    app.include_router(pii_router)
    app.include_router(prompts_router)
    app.include_router(stream_router)
    app.include_router(summarize_router)
    app.include_router(transcript_router)


# ── Factory ──────────────────────────────────────────────────


def create_app() -> fastapi.FastAPI:
    """Create and return a FastAPI application wired with routers."""
    settings = get_config()
    log_filename = resolve_process_log_filename(APP_NAME)
    configure_logging(
        log_dir_path=settings.logs_dir if settings.log_to_file else None,
        log_filename=log_filename,
        formatter=_build_log_formatter(settings.log_format),
        log_level=logging.getLevelNamesMapping()[settings.log_level],
        record_filter=ContextInjectingFilter(field_providers=_CONTEXT_FIELD_PROVIDERS),
        noisy_loggers=_NOISY_LOGGERS,
    )

    container = Container(settings=settings)

    app = CorrelatedFastAPI(
        title=OPENAPI_TITLE,
        description=OPENAPI_DESCRIPTION,
        version=__version__,
        lifespan=create_lifespan,
        openapi_tags=[{"name": tag, "description": tag.description} for tag in APITag],
        servers=OPENAPI_SERVERS,
        contact=OPENAPI_CONTACT,
        license_info=OPENAPI_LICENSE,
        openapi_url=APIRoute.OPENAPI_JSON,
        docs_url=APIRoute.DOCS,
        redoc_url=APIRoute.REDOC,
        responses=GLOBAL_ERROR_RESPONSES,
    )

    app.state.container = container
    app.state.pii_service = container.pii_service
    app.state.prompt_catalog_service = container.prompt_catalog_service
    app.state.summarizer_service = container.summarizer_service
    app.state.transcript_broadcaster = container.transcript_broadcaster

    _register_middleware(app)
    _register_routers(app)
    _enable_azure_monitor(app, settings.applicationinsights_connection_string)

    _mount_frontend(app, directory=settings.server.frontend_directory)

    _logger.info(
        "Application initialized",
        extra={
            "environment": settings.environment,
            "version": __version__,
            "log_file": settings.logs_dir / log_filename
            if settings.log_to_file
            else None,
        },
    )
    return app
