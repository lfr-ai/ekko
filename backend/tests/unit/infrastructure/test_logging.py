"""Regression coverage for redaction at every configured logging sink."""

from __future__ import annotations

import io
import json
import logging
import logging.handlers
from typing import TYPE_CHECKING, Never

import pytest

from ekko.infrastructure.logging import (
    ContextInjectingFilter,
    JsonFormatter,
    TextFormatter,
    configure_logging,
)

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

    from ekko.config.base import AppConfig

pytestmark = pytest.mark.unit

_CPR = "010190-1234"
_MASK = "[CPR-REDACTED]"
_LOGGER_NAMES = ("uvicorn", "uvicorn.error", "uvicorn.access", "LiteLLM", "litellm")


@pytest.fixture
def isolated_logging(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Reset root and noisy loggers so each test configures logging from scratch."""
    root = logging.getLogger()
    root_level = root.level
    for logger in (root, *(logging.getLogger(name) for name in _LOGGER_NAMES)):
        monkeypatch.setattr(logger, "handlers", [])
        monkeypatch.setattr(logger, "level", logging.NOTSET)
        monkeypatch.setattr(logger, "propagate", True)
        monkeypatch.setattr(logger, "disabled", False)

    yield

    for handler in root.handlers[:]:
        root.removeHandler(handler)
        handler.close()
    root.setLevel(root_level)


def _redact(text: str) -> str:
    return text.replace(_CPR, _MASK)


def _stop_composition(**_kwargs: object) -> Never:
    msg = "Logging configured"
    raise RuntimeError(msg)


@pytest.mark.usefixtures("isolated_logging")
def test_create_app_logging_masks_cpr_preserves_numeric_metadata_and_caps_noisy_loggers(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    settings: AppConfig,
) -> None:
    """Verify create app logging masks cpr preserves numeric metadata and caps noisy loggers."""
    import ekko.composition.app_factory as app_factory_module

    settings = settings.model_copy(
        update={"logs_dir": tmp_path, "log_to_file": True, "log_level": "DEBUG"}
    )
    monkeypatch.setattr(app_factory_module, "get_config", lambda: settings)
    monkeypatch.setattr(app_factory_module, "Container", _stop_composition)

    with pytest.raises(RuntimeError, match="Logging configured"):
        app_factory_module.create_app()
    record = logging.LogRecord(
        "ekko", logging.INFO, __file__, 1, "%s 0202905678", (_CPR,), None
    )
    record.created = 1_798_900_000.123
    record.count = 12345678
    logging.getLogger().handle(record)
    for name in ("LiteLLM", "litellm"):
        logging.getLogger(name).info("suppressed library detail")
        logging.getLogger(name).warning("visible library warning %s", _CPR)

    console = capsys.readouterr().err
    file_text = "".join(path.read_text(encoding="utf-8") for path in tmp_path.iterdir())
    for output in (console, file_text):
        assert _CPR not in output
        assert "0202905678" not in output
        assert f"{_MASK} {_MASK}" in output
        assert "count=12345678" in output
        assert logging.Formatter().formatTime(record) in output
        assert "suppressed library detail" not in output
        assert output.count(f"visible library warning {_MASK}") == 2


@pytest.mark.usefixtures("isolated_logging")
@pytest.mark.parametrize("with_extras", [False, True])
def test_configure_logging_redacts_messages_arguments_and_nested_extras_in_both_sinks(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], with_extras: bool
) -> None:
    """Verify configure logging redacts messages arguments and nested extras in both sinks."""
    configure_logging(
        log_dir_path=tmp_path,
        log_filename="ekko.log",
        formatter=TextFormatter(redact=_redact, prioritized_fields=("request_id",)),
        record_filter=ContextInjectingFilter((("request_id", lambda: _CPR),))
        if with_extras
        else None,
    )
    extras = (
        {
            "details": {"people": [_CPR]},
            "count": 12345678,
            "color_message": "ansi",
            "litellm_redacted": object(),
        }
        if with_extras
        else None
    )
    message = f"Direct {_CPR} positional %s"

    logging.getLogger().info(message, _CPR, extra=extras)
    logging.getLogger().info("Mapping %(cpr)s", {"cpr": _CPR})

    for output in (
        capsys.readouterr().err,
        (tmp_path / "ekko.log").read_text(encoding="utf-8"),
    ):
        assert _CPR not in output
        assert f"Direct {_MASK} positional {_MASK}" in output
        assert f"Mapping {_MASK}" in output
        assert "color_message" not in output
        assert "litellm_redacted" not in output
        if with_extras:
            assert (
                f"request_id={_MASK} details={{'people': ['{_MASK}']}} count=12345678"
                in output
            )


@pytest.mark.usefixtures("isolated_logging")
@pytest.mark.parametrize("cached_exception", [False, True])
def test_configure_logging_redacts_exception_and_stack_text_in_both_sinks(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], cached_exception: bool
) -> None:
    """Verify configure logging redacts exception and stack text in both sinks."""
    configure_logging(
        log_dir_path=tmp_path,
        log_filename="ekko.log",
        formatter=TextFormatter(redact=_redact),
    )
    with pytest.raises(ValueError, match=_CPR) as error:
        raise ValueError(_CPR)
    record = logging.LogRecord(
        "ekko",
        logging.ERROR,
        __file__,
        1,
        "Failed",
        (),
        (ValueError, error.value, error.tb),
    )
    record.stack_info = f"Stack (most recent call last):\nsynthetic {_CPR}"
    if cached_exception:
        logging.Formatter().format(record)

    logging.getLogger().handle(record)

    for output in (
        capsys.readouterr().err,
        (tmp_path / "ekko.log").read_text(encoding="utf-8"),
    ):
        assert _CPR not in output
        assert f"ValueError: {_MASK}" in output
        assert f"synthetic {_MASK}" in output


@pytest.mark.usefixtures("isolated_logging")
@pytest.mark.parametrize("access_enabled", [False, True])
def test_configure_logging_routes_server_logs_once_and_preserves_disabled_access(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], access_enabled: bool
) -> None:
    """Verify configure logging routes server logs once and preserves disabled access."""
    bypass = io.StringIO()
    for name in _LOGGER_NAMES[:3]:
        logger = logging.getLogger(name)
        logger.propagate = False
        if name != "uvicorn.access" or access_enabled:
            logger.addHandler(logging.StreamHandler(bypass))
    configure_logging(
        log_dir_path=tmp_path,
        log_filename="ekko.log",
        formatter=TextFormatter(redact=_redact),
    )

    for name in _LOGGER_NAMES[:3]:
        logging.getLogger(name).warning("%s person %s", name, _CPR)

    assert bypass.getvalue() == ""
    for output in (
        capsys.readouterr().err,
        (tmp_path / "ekko.log").read_text(encoding="utf-8"),
    ):
        assert _CPR not in output
        assert output.count(f"uvicorn person {_MASK}") == 1
        assert output.count(f"uvicorn.error person {_MASK}") == 1
        assert output.count(f"uvicorn.access person {_MASK}") == int(access_enabled)


@pytest.mark.usefixtures("isolated_logging")
def test_configure_logging_with_no_log_dir_path_disables_file_handler(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """When log_dir_path is None, no file handler is added."""
    configure_logging(
        log_dir_path=None,
        log_filename="ekko.log",
        formatter=TextFormatter(redact=_redact),
    )

    logging.getLogger().warning("Person %s", _CPR)

    # Only console output, no file handler
    output = capsys.readouterr().err
    assert f"Person {_MASK}" in output

    # Check that there's no rotating file handler
    for handler in logging.getLogger().handlers:
        assert not isinstance(handler, logging.handlers.TimedRotatingFileHandler)


@pytest.mark.usefixtures("isolated_logging")
def test_configure_logging_file_only_keeps_rotation_without_console_output(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Verify configure logging file only keeps rotation without console output."""
    configure_logging(
        log_dir_path=tmp_path,
        log_filename="ekko.log",
        formatter=TextFormatter(redact=_redact),
        to_console=False,
    )

    logging.getLogger().warning("Person %s", _CPR)

    assert capsys.readouterr().err == ""
    assert f"Person {_MASK}" in (tmp_path / "ekko.log").read_text(encoding="utf-8")
    (handler,) = logging.getLogger().handlers
    assert isinstance(handler, logging.handlers.TimedRotatingFileHandler)


@pytest.mark.usefixtures("isolated_logging")
def test_json_formatter_emits_one_redacted_object_per_line_with_extras(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify json formatter emits one redacted object per line with extras."""
    configure_logging(
        log_dir_path=None,
        log_filename="ekko.log",
        formatter=JsonFormatter(redact=_redact),
    )

    logging.getLogger("ekko.test").warning(
        "Person %s", _CPR, extra={"request_id": "abc", "count": 3}
    )

    (line,) = capsys.readouterr().err.splitlines()
    document = json.loads(line)
    assert document["message"] == f"Person {_MASK}"
    assert document["level"] == "WARNING"
    assert document["logger"] == "ekko.test"
    assert document["request_id"] == "abc"
    assert document["count"] == 3
    assert document["timestamp"].endswith("+00:00")
