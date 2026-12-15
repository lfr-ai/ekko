---
description: Script standards — Python or PowerShell only for hooks and scripts
applyTo: "**/*.zsh, **/*.sh, **/*.ps1, **/Taskfile.yml"
---

# Script Conventions

## Language Choice

Hooks and scripts are **Python** (default) or **PowerShell**. Do not add new
`.sh`/`.zsh`/`.bash` files; port any you find. Inline shell inside CI `run:`
steps, Taskfile `cmds:`, and container `RUN` lines is fine.

- **Python (default)** — cross-platform automation, agent hooks, devcontainer
  lifecycle scripts. Run through `uv run` (or `python3` where uv is absent).
- **PowerShell 7+** — Windows-only operator tasks that need cmdlets or
  structured objects.

## Python Scripts

Follow the Python conventions. Additionally: a module docstring with synopsis
and usage, a `main() -> int` entry point with `raise SystemExit(main())`, and
`subprocess.run([...], check=True)` with argument lists (never `shell=True`).
Use `shutil.which` to check a tool exists and `pathlib.Path` for paths.

## PowerShell Standards

Use `#Requires -Version 7.0`, `[CmdletBinding()]`, typed `param()` blocks, and
`$ErrorActionPreference = "Stop"`. Wrap risky calls in `try`/`catch`, log
`$_`/`$_.ScriptStackTrace`, and `exit 1` on failure. Check a command with
`Get-Command uv -ErrorAction SilentlyContinue`; require environment variables
with `if (-not $env:VAR) { throw "VAR is required" }`.

## Taskfile.yml

Every task declares `desc:` for discoverability. Use `deps:` for tasks that can
run in parallel, `cmds:` for sequential steps, `dir:` to change working
directory, and `silent: true` for status/help-only tasks. Delegate non-trivial
logic to a Python script instead of multi-line shell.

## Security

- **No secrets in scripts** — read from the environment or a secret manager and
  fail fast when missing; never hardcode a literal value.
- **Validate input** against an explicit allow-pattern before use.
- **Never interpolate input into a shell string** — pass argument lists.

## Documentation

Every script states, at the top: a one-line synopsis, usage, each parameter,
and at least one example invocation (Python: module docstring; PowerShell:
comment-based help).
