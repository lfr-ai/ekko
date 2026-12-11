"""Shared stdin, payload, and audit-log primitives for the agent hook scripts.

Stdlib-only so every hook runs as ``uv run --no-project python <script>``
without a project sync.
"""

from __future__ import annotations

from datetime import UTC, datetime
import json
from pathlib import Path
import sys
from typing import TypeIs

type JsonObject = dict[str, object]

_LOG_FILENAME = "guard.log"
# One backup keeps at most ~2 MiB of hook history per guard.
_MAX_LOG_BYTES = 1024 * 1024


def is_object(value: object) -> TypeIs[JsonObject]:
    """Narrow a decoded JSON value to an object with string keys.

    Args:
        value (object): Decoded JSON value.

    Returns:
        TypeIs[JsonObject]: Whether the value is a JSON object.
    """
    return isinstance(value, dict)


def read_stdin_json() -> object | None:
    """Parse the hook payload from stdin.

    Returns:
        object | None: Decoded payload, or ``None`` when stdin is not valid JSON.
    """
    try:
        return json.loads(sys.stdin.buffer.read().decode("utf-8"))
    except UnicodeDecodeError, json.JSONDecodeError:
        return None


def cwd_from(payload: object) -> Path:
    """Resolve the session working directory from a hook payload.

    Args:
        payload (object): Decoded hook payload.

    Returns:
        Path: Payload ``cwd`` when present, otherwise the process directory.
    """
    cwd = payload.get("cwd") if is_object(payload) else None
    return Path(cwd) if isinstance(cwd, str) and cwd else Path.cwd()


def tool_input_from(payload: object) -> object:
    """Extract the tool input across Claude and Copilot payload shapes.

    Copilot sends ``toolArgs`` as a JSON-encoded string; it is decoded so
    policy checks see the same object shape as Claude's ``tool_input``.

    Args:
        payload (object): Decoded hook payload.

    Returns:
        object: Tool input, or ``None`` when absent.
    """
    if not is_object(payload):
        return None
    tool_input = payload.get("tool_input", payload.get("toolArgs"))
    if not isinstance(tool_input, str):
        return tool_input
    try:
        decoded: object = json.loads(tool_input)
    except ValueError:
        return tool_input
    return decoded if is_object(decoded) else tool_input


def command_from(tool_input: object) -> str:
    """Extract a shell command from a tool input.

    Args:
        tool_input (object): Tool input from the hook payload.

    Returns:
        str: Shell command, or an empty string for non-shell tools.
    """
    if isinstance(tool_input, str):
        return tool_input
    command = tool_input.get("command") if is_object(tool_input) else None
    return command if isinstance(command, str) else ""


def append_audit_log(log_dir: str, entry: JsonObject) -> None:
    """Append one JSON-line audit entry; never fails the hook.

    A full ``guard.log`` is first moved to ``guard.log.1``, replacing the
    previous backup.

    Args:
        log_dir (str): Directory that holds ``guard.log``.
        entry (JsonObject): Audit fields to record.
    """
    record = {"timestamp": datetime.now(UTC).isoformat(), **entry}
    try:
        directory = Path(log_dir)
        directory.mkdir(parents=True, exist_ok=True)
        log_path = directory / _LOG_FILENAME
        if log_path.exists() and log_path.stat().st_size >= _MAX_LOG_BYTES:
            log_path.replace(log_path.with_name(f"{_LOG_FILENAME}.1"))
        with log_path.open("a", encoding="utf-8") as log:
            log.write(json.dumps(record) + "\n")
    except OSError:
        # Policy decisions must not depend on optional audit logging.
        return
