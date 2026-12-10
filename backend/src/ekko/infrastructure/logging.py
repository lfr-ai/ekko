"""Structured logging foundation.

Configures the stdlib ``logging`` root logger with a rotating file sink and
an optional console sink. Text output appends structured ``extra`` fields to
each line as ``key=value`` tokens; JSON output emits one object per line for
log aggregators. Both redact the complete emitted text. An optional filter
injects contextual values (such as the request and trace ids) at emit time.

Callers pass a short human-readable message and attach structured data via the
``extra`` mapping, for example::

    _logger.info("Remote document loaded", extra={"size_bytes": 2048})
"""

from __future__ import annotations

from datetime import UTC, datetime
import json
import logging
import logging.handlers
from multiprocessing import current_process
import os
from typing import TYPE_CHECKING, final, override

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

_FORMAT = "{asctime} {levelname} {name} {module}.{funcName}:{lineno} - {message}"
_LOG_BACKUP_COUNT = 10

# Attribute names present on every LogRecord, plus third-party bookkeeping markers
# (uvicorn's colored duplicate message, LiteLLM's redaction stamp); anything else
# is a caller "extra".
_STANDARD_LOG_RECORD_FIELDS = frozenset(logging.makeLogRecord({}).__dict__) | {
    "message",
    "asctime",
    "color_message",
    "litellm_redacted",
}


def resolve_process_log_filename(stem: str) -> str:
    """Build a process-safe ``.log`` filename from ``stem``.

    Worker processes receive a pid-scoped name (``<stem>.<pid>.log``) so multiple
    workers never write to the same rotating file concurrently.
    """
    if current_process().name == "MainProcess":
        return f"{stem}.log"
    return f"{stem}.{os.getpid()}.log"


@final
class ContextInjectingFilter(logging.Filter):
    """Inject contextual field values into log records at emit time."""

    def __init__(
        self, field_providers: tuple[tuple[str, Callable[[], str | None]], ...]
    ):
        """Store the field providers used to enrich records.

        Args:
            field_providers (tuple[tuple[str, Callable[[], str | None]], ...]):
                Pairs of field name and a lazy provider returning its value.
        """
        super().__init__()
        self._field_providers = field_providers

    @override
    def filter(self, record: logging.LogRecord) -> bool:
        """Attach available provider values to the record and always keep it."""
        for field_name, field_provider in self._field_providers:
            if field_value := field_provider():
                setattr(record, field_name, field_value)
        return True


@final
class TextFormatter(logging.Formatter):
    """Append structured ``extra`` record fields to the base log line."""

    def __init__(
        self,
        *,
        redact: Callable[[str], str],
        prioritized_fields: tuple[str, ...] | None = None,
    ):
        """Store redaction and optional field-priority ordering.

        Args:
            redact (Callable[[str], str]): Pure redaction applied to emitted text.
            prioritized_fields (tuple[str, ...] | None): Fields to render first,
                in the given order, ahead of any remaining extras.
        """
        super().__init__(fmt=_FORMAT, style="{")
        self._redact = redact
        self._prioritized_fields = prioritized_fields or ()
        self._prioritized_field_set = frozenset(self._prioritized_fields)

    @override
    def format(self, record: logging.LogRecord) -> str:
        """Render the base log line with structured extra fields appended as ``key=value``."""
        base_line = super().format(record)

        extra_fields = _extra_fields(record)
        if not extra_fields:
            return self._redact(base_line)

        if not self._prioritized_fields:
            ordered_field_names = list(extra_fields)
        else:
            ordered_field_names = [
                name for name in self._prioritized_fields if name in extra_fields
            ]
            ordered_field_names.extend(
                name for name in extra_fields if name not in self._prioritized_field_set
            )

        rendered_extras = " ".join(
            f"{name}={extra_fields[name]}" for name in ordered_field_names
        )
        return self._redact(f"{base_line} | {rendered_extras}")


@final
class JsonFormatter(logging.Formatter):
    """Render each record as one JSON object for log aggregators."""

    def __init__(self, *, redact: Callable[[str], str]):
        """Store the redaction applied to the serialized line.

        Args:
            redact (Callable[[str], str]): Pure redaction applied to emitted text.
        """
        super().__init__()
        self._redact = redact

    @override
    def format(self, record: logging.LogRecord) -> str:
        """Serialize the record, its extras, and any exception as one JSON line."""
        document: dict[str, object] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            **_extra_fields(record),
        }
        if record.exc_info:
            document["exception"] = self.formatException(record.exc_info)
        if record.stack_info:
            document["stack"] = self.formatStack(record.stack_info)
        return self._redact(json.dumps(document, default=str, ensure_ascii=False))


def _extra_fields(record: logging.LogRecord) -> dict[str, object]:
    """Caller-supplied ``extra`` fields of ``record``."""
    return {
        field_name: field_value
        for field_name, field_value in record.__dict__.items()
        if field_name not in _STANDARD_LOG_RECORD_FIELDS
    }


def _prepare_handler(
    handler: logging.Handler,
    *,
    level: int,
    formatter: logging.Formatter,
    record_filter: logging.Filter | None,
) -> logging.Handler:
    """Apply level, formatter, and optional filter to a handler.

    Args:
        handler (logging.Handler): Handler to configure.
        level (int): Minimum severity the handler emits.
        formatter (logging.Formatter): Formatter applied to records.
        record_filter (logging.Filter | None): Optional enrichment filter.

    Returns:
        logging.Handler: Configured handler.
    """
    handler.setLevel(level)
    handler.setFormatter(formatter)
    if record_filter:
        handler.addFilter(record_filter)
    return handler


def configure_logging(
    *,
    log_dir_path: Path | None,
    log_filename: str,
    formatter: logging.Formatter,
    log_level: int = logging.INFO,
    to_console: bool = True,
    record_filter: logging.Filter | None = None,
    noisy_loggers: tuple[str, ...] | None = None,
) -> None:
    """Configure the root logger with optional rotating file and console sinks.

    Args:
        log_dir_path (Path | None): Directory for the log file, created if absent;
            ``None`` disables the file sink (containers log to stdout/stderr only).
        log_filename (str): Log filename for the current process.
        formatter (logging.Formatter): Formatter shared by every sink, normally a
            redacting ``TextFormatter`` or ``JsonFormatter``.
        log_level (int): Minimum severity emitted by the root logger.
        to_console (bool): Whether to mirror logs to ``stderr``.
        record_filter (logging.Filter | None): Optional enrichment filter applied
            to every handler.
        noisy_loggers (tuple[str, ...] | None): Third-party logger names forced to
            ``WARNING`` so they do not flood the output.
    """
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    for handler in root_logger.handlers[:]:
        handler.close()
        root_logger.removeHandler(handler)

    if log_dir_path is not None:
        log_dir_path.mkdir(parents=True, exist_ok=True)
        file_handler = logging.handlers.TimedRotatingFileHandler(
            filename=log_dir_path / log_filename,
            when="W0",
            backupCount=_LOG_BACKUP_COUNT,
            encoding="utf-8",
            delay=True,
        )
        root_logger.addHandler(
            _prepare_handler(
                file_handler,
                level=log_level,
                formatter=formatter,
                record_filter=record_filter,
            )
        )

    if to_console:
        root_logger.addHandler(
            _prepare_handler(
                logging.StreamHandler(),
                level=log_level,
                formatter=formatter,
                record_filter=record_filter,
            )
        )

    _route_library_loggers(noisy_loggers or ())


def _route_library_loggers(noisy_loggers: tuple[str, ...]) -> None:
    """Send server and library records through the root sinks, capping noisy ones."""
    for logger_name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        server_logger = logging.getLogger(logger_name)
        # Uvicorn disables access logging by clearing handlers and propagation.
        if (
            logger_name == "uvicorn.access"
            and not server_logger.handlers
            and not server_logger.propagate
        ):
            # Also prevent WARNING+ records from leaking through lastResort.
            server_logger.disabled = True
            continue
        server_logger.handlers.clear()
        server_logger.propagate = True

    for logger_name in noisy_loggers:
        noisy_logger = logging.getLogger(logger_name)
        noisy_logger.handlers.clear()
        noisy_logger.setLevel(logging.WARNING)
        noisy_logger.propagate = True
