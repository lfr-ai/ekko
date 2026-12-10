# Lessons

Proven gotchas and their recoveries. One entry per lesson; include the
evidence (file, command, or check) that verified it. Remove an entry once it
is stale (the cited file moved/deleted, or the underlying tool changed).

- Windows/OneDrive: `uv run` env vars must be set via `$env:NAME='value'; uv ...`
  in PowerShell, not POSIX-style `NAME=value uv ...` — the latter fails
  silently on Windows tasks. See [Taskfile.yml](../Taskfile.yml).
- `backend/tests` and root `tests/` cannot be invoked in one pytest run (both
  ship a `conftest.py`, causing `ImportPathMismatchError`); run them from their
  respective directories separately.
- Pytest 9 renamed `xfail_strict` to `strict_xfail` (the old name remains an
  alias). Use the current name in both config files; verify with `pytest --help`
  and the [pytest configuration reference](https://docs.pytest.org/en/stable/reference/reference.html#confval-strict_xfail).
- Run naming guards against every source root in `PROJECT.md`; root-only
  defaults can pass without scanning a backend under `backend/src`.
- Playwright Firefox crashed natively ("frame.evaluate: Page crashed") in the
  axe scan while the Transcript textarea was named via `aria-labelledby` pointing
  at a card-title `div`. A native `<Label htmlFor>` + `id` fixed it, and the axe
  test needed no changes. Prefer native labels for form controls. See
  [summarize-page.tsx](../frontend/src/presentation/pages/summarize-page.tsx)
  and `bunx playwright test --project=firefox`.
- Copilot (CLI/Agent Host) also runs `.claude/settings.json` hooks, does not set
  `CLAUDE_PROJECT_DIR`, and fails `preToolUse` closed on any non-zero exit, so a
  Claude-format hook (`"command": "uv"` + `args`, `${CLAUDE_PROJECT_DIR}/...`)
  denied every tool with "hook errored". Keep every hook a single repo-relative
  command through the fail-open `.agents/guard/run_hook.py`, ending in `; exit 0`
  so a missing `uv`/Python also exits `0` (decisions go via stdout JSON only);
  the guard's `_check_hook_portability` enforces it. Source: the
  [Copilot hooks reference](https://docs.github.com/en/copilot/reference/hooks-reference).
