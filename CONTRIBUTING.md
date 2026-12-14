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
- `task test:browser` for mocked browser journeys; `task test:e2e` for full-stack journeys against the real API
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

Branch and tag rulesets live in [`.github/rulesets/`](.github/rulesets/) and the
label inventory in [`.github/labels.yml`](.github/labels.yml). Maintainers
import a ruleset with
`gh api -X POST repos/lfr-ai/ekko/rulesets --input .github/rulesets/main.json`.

## License

By contributing, you agree your contributions are licensed under the MIT License.
