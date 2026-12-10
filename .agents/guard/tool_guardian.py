"""Tool Guardian: deterministic PreToolUse policy shared by every agent runtime.

Wired through ``.agents/guard/run_hook.py`` from ``.claude/settings.json`` and
``.github/hooks/tool-guardian.json``.
Agents may read, edit, and delete workspace files as long as targets stay inside
the workspace (never ``.git``, a drive/home root, or a path outside it).
Database, Azure, Git, and other external-resource mutations stay denied.
"""

from __future__ import annotations

import json
import os
import re
import sys
from typing import TYPE_CHECKING

from hook_io import (
    append_audit_log,
    command_from,
    cwd_from,
    is_object,
    read_stdin_json,
    tool_input_from,
)

if TYPE_CHECKING:
    from pathlib import Path

_DEFAULT_LOG_DIR = "logs/copilot/tool-guardian"

_DATABASE_MARKERS = ("database", "mssql", "mysql", "pgsql", "postgres")
_MUTATING_SQL_WORDS = frozenset({
    "alter", "analyze", "call", "comment", "copy", "create", "delete", "do",
    "drop", "grant", "insert", "lock", "merge", "refresh", "reindex", "revoke",
    "set", "truncate", "update", "upsert", "vacuum",
})  # fmt: skip
_CYPHER_MARKER = "cypher"
_MUTATING_CYPHER_WORDS = frozenset({
    "create", "delete", "detach", "drop", "foreach", "load", "merge", "remove",
    "set",
})  # fmt: skip
_DATABASE_MUTATION_MARKERS = (
    "bulk_load", "create", "delete", "drop", "execute", "import", "insert",
    "modify", "remove", "restore", "truncate", "update", "upsert", "write",
)  # fmt: skip
_DATABASE_READ_MARKERS = (
    "capabilit", "change_database", "connect", "context", "describe",
    "disconnect", "export", "get", "list", "open_script", "query_plan",
    "schema", "visualize",
)  # fmt: skip
_AZURE_MUTATION_WORDS = frozenset({
    "add", "apply", "assign", "cancel", "create", "delete", "deploy", "disable",
    "enable", "import", "invoke", "migrate", "modify", "patch", "post",
    "provision", "purge", "put", "remove", "restart", "run", "scale", "set",
    "start", "stop", "update", "upload", "write",
})  # fmt: skip
_AZURE_READ_WORDS = frozenset({
    "advisor", "bestpractices", "build", "build-params", "capabilities", "check",
    "decompile", "describe", "diagnostics", "export", "format", "get", "health",
    "learn", "list", "logs", "metrics", "preview", "query", "read", "schema",
    "search", "show", "status", "validate", "what-if",
})  # fmt: skip
_DELETE_COMMANDS = frozenset({
    "del", "erase", "rd", "rmdir", "rm", "unlink", "remove-item",
})  # fmt: skip
_DATABASE_CLIENTS = frozenset({"mysql", "pgcli", "psql", "sqlcmd", "sqlite3"})
_DATABASE_SHELL_MUTATIONS = (
    "alembic upgrade", "alembic downgrade", "alembic stamp",
    "task db:migrate", "task db:stamp", "task db:conditions:sync",
)  # fmt: skip
_INFRASTRUCTURE_MUTATIONS = {
    "azd": frozenset({"deploy", "provision", "up"}),
    "helm": frozenset({"install", "rollback", "uninstall", "upgrade"}),
    "kubectl": frozenset({
        "annotate", "apply", "autoscale", "cordon", "create", "delete", "drain",
        "edit", "label", "patch", "replace", "scale", "set", "taint",
    }),
    "pulumi": frozenset({"cancel", "destroy", "import", "refresh", "up"}),
    "terraform": frozenset({"apply", "destroy", "import", "taint", "untaint"}),
}  # fmt: skip
_DOCKER_DESTRUCTIVE_OPERATIONS = frozenset({"down", "prune", "rm"})
_DOCKER_VOLUME_FLAGS = frozenset({"v", "volumes"})

_WORD_PATTERN = re.compile(r"[a-z][a-z0-9_-]*")
_SEGMENT_SEPARATOR = re.compile(r"[;&|\r\n]+")
_EXECUTABLE_SUFFIX = re.compile(r"\.(?:cmd|exe)$")
_SQL_NOISE = re.compile(r"/\*.*?\*/|--[^\r\n]*|'(?:''|[^'])*'", re.DOTALL)
_SQL_ROW_LOCK = re.compile(r"\bfor\s+(?:no\s+key\s+)?update\b", re.IGNORECASE)
_SQL_READ_START = re.compile(
    r"^\s*(?:describe|explain|pragma|select|show|with)\b", re.IGNORECASE
)
_CYPHER_READ_START = re.compile(
    r"^\s*(?:call\s*\{|explain|match|profile|return|unwind|with)\b", re.IGNORECASE
)
_INLINE_DELETE = re.compile(
    r"\b(?:Directory|File)\.Delete\s*\(|\b(?:fs\.rmSync|os\.remove|shutil\.rmtree)\s*\(",
    re.IGNORECASE,
)
_DRIVE_ROOT = re.compile(r"^[a-z]:/?$")
_HOME_TOKENS = frozenset({"", "/", "~", ".git", "$home", "%userprofile%"})


def _normalize_tool_name(value: object) -> str:
    return value.lower().replace("-", "_") if isinstance(value, str) else ""


def _words(value: str) -> list[str]:
    return _WORD_PATTERN.findall(value.lower())


def _has_word(value: str, candidates: frozenset[str]) -> bool:
    return any(word in candidates for word in _words(value))


def _has_marker(value: str, markers: tuple[str, ...]) -> bool:
    return any(marker in value for marker in markers)


def _segments(command: str) -> list[str]:
    return [part.strip() for part in _SEGMENT_SEPARATOR.split(command) if part.strip()]


def _executable(token: str) -> str:
    return _EXECUTABLE_SUFFIX.sub("", token.lower())


def _program(segment: str) -> tuple[str, list[str]]:
    tokens = _words(segment)
    return (_executable(tokens[0]) if tokens else ""), tokens


def _strings(value: object) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [text for item in value for text in _strings(item)]
    if is_object(value):
        return [text for item in value.values() for text in _strings(item)]
    return []


def _sql_query_denial(tool_input: object) -> str | None:
    sql = _SQL_NOISE.sub(" ", "\n".join(_strings(tool_input)))
    if _has_word(sql, _MUTATING_SQL_WORDS) or _SQL_ROW_LOCK.search(sql):
        return "Mutating SQL is disabled; agents may execute read-only queries only."
    if not _SQL_READ_START.match(sql):
        return "The database query could not be proven read-only and was denied."
    return None


def _database_denial(tool_name: str, tool_input: object) -> str | None:
    if not _has_marker(tool_name, _DATABASE_MARKERS):
        return None
    if _has_marker(tool_name, _DATABASE_MUTATION_MARKERS):
        return (
            "Database mutation tools are disabled; use a read-only query tool "
            "and read-only credentials."
        )
    if "query" in tool_name:
        return _sql_query_denial(tool_input)
    if _has_marker(tool_name, _DATABASE_READ_MARKERS):
        return None
    return "Unknown database operations are denied by the read-only agent policy."


def _cypher_denial(tool_name: str, tool_input: object) -> str | None:
    if _CYPHER_MARKER not in tool_name:
        return None
    query = "\n".join(_strings(tool_input))
    if _has_word(query, _MUTATING_CYPHER_WORDS):
        return (
            "Mutating Cypher is disabled; agents may run read-only graph queries only."
        )
    if not _CYPHER_READ_START.match(query):
        return "The Cypher query could not be proven read-only and was denied."
    return None


def _azure_denial(tool_name: str, tool_input: object) -> str | None:
    is_exempt = tool_name == "azure_auth_set_auth_context" or (
        is_object(tool_input) and tool_input.get("learn") is True
    )
    if "azure" not in tool_name or is_exempt:
        return None
    command = tool_input.get("command") if is_object(tool_input) else None
    operation = command if isinstance(command, str) else tool_name
    if _has_word(operation, _AZURE_MUTATION_WORDS):
        return (
            "Azure mutations are disabled; agents may inspect resources and "
            "validate local artifacts only."
        )
    if _has_word(operation, _AZURE_READ_WORDS):
        return None
    return "Unknown Azure operations are denied by the read-only agent policy."


def _is_read_only_az(tokens: list[str]) -> bool:
    if any(word in _AZURE_MUTATION_WORDS and word != "set" for word in tokens):
        return False
    is_account_set = tokens[1:3] == ["account", "set"]
    is_login = tokens[1:2] == ["login"]
    return is_account_set or is_login or any(t in _AZURE_READ_WORDS for t in tokens)


def _azure_shell_denial(command: str) -> str | None:
    for segment in _segments(command):
        program, tokens = _program(segment)
        if program == "az" and not _is_read_only_az(tokens):
            return (
                "Azure CLI operations must be provably read-only; resource "
                "mutations are disabled."
            )
    return None


def _is_protected_target(target: str) -> bool:
    normalized = target.replace("\\", "/").lower()
    while len(normalized) > 1 and normalized.endswith("/"):
        normalized = normalized[:-1]
    is_git_path = normalized.endswith("/.git") or "/.git/" in normalized
    return (
        normalized in _HOME_TOKENS or is_git_path or bool(_DRIVE_ROOT.match(normalized))
    )


def _is_within(target: str, cwd: Path) -> bool:
    root = cwd.resolve()
    return (root / target).resolve().is_relative_to(root)


def _deletes_outside_workspace(command: str, cwd: Path) -> bool:
    for segment in _segments(command):
        program, _tokens = _program(segment)
        if program not in _DELETE_COMMANDS:
            continue
        targets = [arg for arg in segment.split()[1:] if not arg.startswith("-")]
        if not targets:
            return True
        if any(_is_protected_target(t) or not _is_within(t, cwd) for t in targets):
            return True
    return False


def _mutates_infrastructure(command: str) -> bool:
    for segment in _segments(command):
        program, tokens = _program(segment)
        if program == "func" and "publish" in tokens:
            return True
        mutations = _INFRASTRUCTURE_MUTATIONS.get(program, frozenset())
        if any(token in mutations for token in tokens):
            return True
    return False


def _destroys_docker_state(command: str) -> bool:
    for segment in _segments(command):
        program, tokens = _program(segment)
        if program != "docker":
            continue
        operation_index = 2 if tokens[1:2] == ["compose"] else 1
        operation = tokens[operation_index] if len(tokens) > operation_index else ""
        removes_volumes = operation != "down" or bool(
            _DOCKER_VOLUME_FLAGS & set(tokens)
        )
        if operation in _DOCKER_DESTRUCTIVE_OPERATIONS and removes_volumes:
            return True
    return False


def _uses_database_shell(command: str) -> bool:
    normalized = command.lower()
    invokes_client = any(
        _executable(token) in _DATABASE_CLIENTS for token in _words(normalized)
    )
    return invokes_client or _has_marker(normalized, _DATABASE_SHELL_MUTATIONS)


def _invokes_git(command: str) -> bool:
    return any(_program(segment)[0] == "git" for segment in _segments(command))


def _shell_denial(command: str, cwd: Path) -> str | None:
    checks = (
        (
            _invokes_git(command),
            "Git commands are disabled for agents in this repository.",
        ),
        (
            bool(_INLINE_DELETE.search(command)),
            (
                "Deletions via inline code (fs/os/shutil/.NET APIs) are disabled; use a "
                "direct shell delete command scoped to the workspace instead."
            ),
        ),
        (
            _deletes_outside_workspace(command, cwd),
            (
                "Deletion targets must resolve inside the current workspace; refusing "
                "paths outside it, '.git', or drive/home roots."
            ),
        ),
        (
            _uses_database_shell(command),
            "Database mutations and database shell clients are disabled for agents.",
        ),
        (
            _mutates_infrastructure(command),
            "External infrastructure mutations are disabled for agents.",
        ),
        (
            _destroys_docker_state(command),
            "Destructive Docker operations are disabled for agents.",
        ),
    )
    reason = next((message for denied, message in checks if denied), None)
    return reason or _azure_shell_denial(command)


def evaluate(payload: object) -> tuple[bool, str | None]:
    """Evaluate one hook payload against the read-only agent policy.

    Args:
        payload (object): Decoded PreToolUse payload.

    Returns:
        tuple[bool, str | None]: Whether the payload is malformed, and the
            denial reason (``None`` when the tool call is allowed).
    """
    if not is_object(payload):
        return True, "Tool Guardian received a non-object payload."
    tool_name = _normalize_tool_name(payload.get("tool_name", payload.get("toolName")))
    tool_input = tool_input_from(payload)
    if not tool_name:
        return True, "Tool Guardian payload is missing a tool name."
    if tool_input is None:
        tool_input = {}
    command = command_from(tool_input)
    reason = (
        _database_denial(tool_name, tool_input)
        or _cypher_denial(tool_name, tool_input)
        or _azure_denial(tool_name, tool_input)
        or (_shell_denial(command, cwd_from(payload)) if command else None)
    )
    return False, reason


def _audit(tool_name: str, outcome: str, reason: str) -> None:
    log_dir = os.environ.get("TOOL_GUARD_LOG_DIR") or _DEFAULT_LOG_DIR
    append_audit_log(log_dir, {"tool": tool_name, "outcome": outcome, "reason": reason})


def _deny_output(reason: str) -> str:
    decision = {"permissionDecision": "deny", "permissionDecisionReason": reason}
    hook_output = {"hookEventName": "PreToolUse", **decision}
    return json.dumps(
        {**decision, "hookSpecificOutput": hook_output}, separators=(",", ":")
    )


def main() -> int:
    """Run the guardian over the stdin payload.

    Unreadable or unrecognized payloads are audited and skipped rather than
    denied: Copilot fails ``preToolUse`` closed, so treating an unexpected
    payload shape as a denial would block every tool call.

    Returns:
        int: Always ``0``; denials are reported through the stdout JSON.
    """
    payload = read_stdin_json()
    malformed, reason = evaluate(payload)
    raw_name = (
        payload.get("tool_name", payload.get("toolName"))
        if is_object(payload)
        else None
    )
    tool_name = _normalize_tool_name(raw_name) or "unknown"
    if malformed:
        _audit(tool_name, "skipped", reason or "malformed payload")
        sys.stderr.write(f"{reason}\n")
        return 0
    if reason:
        _audit(tool_name, "denied", reason)
        sys.stdout.write(_deny_output(reason) + "\n")
    else:
        _audit(tool_name, "allowed", "read-only or workspace-local operation")
    return 0


if __name__ == "__main__":
    sys.exit(main())
