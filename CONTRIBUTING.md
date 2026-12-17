# Contributing

## Quick Reference

1. Fork and create a branch (`feature/...`, `fix/...`, `chore/...`)
2. Install: `task bootstrap`
3. Develop following project conventions
4. Validate: `task verify`
5. Commit: `task commit` (Conventional Commits enforced)
6. Push and open a pull request

## Setup

```bash
task bootstrap
cp .env.example .env  # Add your API keys
```

**Prerequisites**: Python 3.14, [uv](https://astral.sh/uv), [Bun](https://bun.sh), [Task](https://taskfile.dev)

## Validation

```bash
task check      # Fast inner loop: format (writes files), lint, architecture, types, fast unit tests
task verify     # Full gate: also API contract, security, all tests, browser E2E, build
```

Pre-commit hooks install automatically via `task bootstrap`. They enforce formatting, linting, type checking, security scanning, and architecture boundaries.

Run `task pre-commit -- jscpd --hook-stage manual` to check for copy-paste
duplication across Python, JavaScript, TypeScript, and Bicep.

### Agent packages

`task agent-config:validate` checks the committed Copilot and Claude setup.
CI separately validates [the APM policy](apm-policy.yml). Until the
[agent-kit profiles](apm.yml) have a published release and a reviewed lock,
this is **not** a package installation or an audit.

After the pinned release exists, follow the [APM setup](PROJECT.md#agent-packages-apm)
in a clean checkout. Review the generated files and commit `apm.lock.yaml`.
Remove the temporary warning step and the lock-presence condition in
[CI](.github/workflows/ci.yml) in that PR so subsequent lock deletion fails.
CI installs frozen packages with scripts and binaries disabled, then audits
them against the explicit policy.

## Conventions

### Python

- Python 3.14, full type hints, Google-style docstrings
- `@dataclass(frozen=True, slots=True, kw_only=True)` for value types
- Named constants (no magic numbers/strings)
- Structured logging via `logging.getLogger(__name__)` (never `print()`)
- Exception chaining: `raise X(...) from err`

### Architecture

Clean Architecture — dependencies flow inward: `presentation → application → core`, with `infrastructure` and `ai` implementing `core` ports.
See [docs/architecture.md](docs/architecture.md) for the full layer breakdown.

### Testing

- `backend/tests/`: unit, integration, property, performance, and API E2E
- `frontend/tests/`: Vitest component/client tests (`unit/`) and mocked Playwright browser journeys (`browser/`)
- `frontend/e2e/`: Playwright full-stack journeys against the real backend
- `.agents/guard/tests/`: agent-configuration validators
- `task test:backend -- tests/unit` or `task test:frontend` for focused feedback
- `task test:backend -- tests/e2e` for composed API flows
- `task test:browser` for mocked browser journeys; `task test:e2e` for full-stack journeys against the real API.
  Separate Vite modes keep the mocked, full-stack and recording servers independent.
- `task bootstrap` installs the Playwright browsers
- Provider calls are mocked at the external boundary; tests need no paid credentials

### Frontend

React 19 + TypeScript strict + Tailwind v4 + shadcn/ui · No `any`

## Commits & Branches

Format: `type(scope): subject` — Types: `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `perf`, `ci`, `build`

Branches: `feature/...`, `fix/...`, `chore/...`, `docs/...`

## Code of Conduct

Participation in this project is governed by [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## Security

Report vulnerabilities privately as described in [SECURITY.md](SECURITY.md).

Secrets are scanned on commit via `detect-secrets`. Update baselines only after confirming false positives:

```bash
cd backend && uv run detect-secrets scan --update ../.secrets.baseline
```

## Pull Requests

1. `task verify` passes
2. Docs updated for API/behavior changes
3. Tests added for new functionality
4. Review requested from maintainers
5. Title is a Conventional Commit (`feat: …`, `fix: …`); PRs are squash-merged and the title becomes the commit

## Repository Settings

`main` is the only long-lived branch. Rulesets live in
[`.github/rulesets/`](.github/rulesets/) and mirror agent-kit:

| Ruleset | Enforces |
| --- | --- |
| `main checks` | No deletion or force-push, linear history, required checks `All checks passed`, `Conventional Commit title`, `Dependency changes`, CodeQL gate |
| `main review` | Squash-only PRs, 1 approval after the last push, resolved threads, Copilot review |
| `release tag protection` | `v*` tags cannot be moved or deleted |

The files are templates, not automatically applied by Actions. Compare them
with the active rules before changing a ruleset. Add a required status only
after it reports successfully on a test PR. After editing a file, update the
live ruleset by id
(`gh api repos/lfr-ai/ekko/rulesets --jq '.[] | "\(.id) \(.name)"'`), for example
`gh api -X PUT repos/lfr-ai/ekko/rulesets/<id> --input .github/rulesets/main-checks.json`.
The label inventory lives in [`.github/labels.yml`](.github/labels.yml).

Moving a local checkout does not change `origin` or require reinitializing
GitHub Actions, GitHub Apps, or Azure OIDC. Stop local services, check for linked
worktrees, and move the checkout with its `.git` directory. From the new path,
move the old Python virtual environment out of the checkout, then run
`task bootstrap` to recreate it and `task verify` to validate the new checkout.
Check any local workspace settings or Compose mounts that use absolute paths.

Once `Dependency changes` is required and reports on PRs, successful `CI` runs
can trigger auto-merge for eligible Dependabot-only commits.
[`dependabot-auto-merge.yml`](.github/workflows/dependabot-auto-merge.yml)
approves the tested commit and requests a squash merge. GitHub still enforces
the remaining checks and review rules. Major bumps and branches a
maintainer pushed to wait for human review. This needs Actions permission to
approve pull requests (Settings → Actions → General).

After rolling out a CI or auto-merge fix, request `@dependabot rebase` on
blocked bot PRs so the checks run against current `main`. Rerunning an old
workflow uses the original revision and will not pick up a workflow fix.
Verify that an automated merge starts any expected `main` push workflows:
events created by `GITHUB_TOKEN` generally do not start another workflow.

[CodeRabbit](.coderabbit.yaml) provides advisory review; verify the app has
access to this repository before expecting reviews. [Codecov](codecov.yml)
reports frontend and backend coverage; the
[coverage workflow](.github/workflows/codecov.yml) uploads using OIDC for
same-repository runs. Neither service is a required check in the rulesets.

## License

By contributing, you agree your contributions are licensed under the MIT License.
