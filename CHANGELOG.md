# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Editable default summary template covering overview, decisions, action items,
  and open questions, with format/focus guidance and a reset action.
- Distinct "echo e" brand mark: a light-background `icon.svg` plus one
  multi-size `favicon.ico` that doubles as the `ekko.exe` Windows icon. The
  header uses the same mark through a `BrandMark` component instead of a
  generic Lucide icon.
- App-wide 1 MiB request body limit (`413 CONTENT_TOO_LARGE`) and GZip
  compression for responses of at least 1 KiB, both documented as global
  OpenAPI errors.
- Hidden `GET /readiness` alias of the health handler, used by the Container
  App readiness probe. Routers are registered through one aggregator
  (`presentation/api/router.py`), and the health module is now `routes/root.py`.
- Storybook 11 component workbench under `frontend/.storybook/` with the
  accessibility addon, a global providers decorator (tooltips and toasts),
  and stories for the Button primitive and the feature
  components. Feature stories use typed fixtures instead of
  network calls, and play functions cover the interactions. A Vitest suite
  (`tests/unit/stories.test.tsx`) renders every story and runs its play
  function through portable stories. Run `task frontend:storybook` to browse
  components on port 6006.
- zizmor GitHub Actions security audit as a pre-commit hook
  (`.github/zizmor.yml`), aligned with `lfr-ai/agent-kit`.
- `GET /prompts?include_content=true` returns each prompt's resolved version
  (Langfuse version number or `local-<sha8>` checksum) for API consumers.
- Startup resolves every managed prompt once, so a missing Langfuse or bundled
  prompt fails startup instead of the first request.
- Mocked Playwright browser suite (`frontend/tests/browser`, `task test:browser`)
  and a full-stack Playwright suite (`frontend/e2e`, `task test:e2e`) that
  boots the real backend; CI runs both as separate jobs.
- Optional Azure Monitor alerting in Bicep and Terraform: an action group and an
  HTTP 5xx metric alert on the Container App, enabled by `ALERT_EMAIL`.
- `check-backend-architecture` pre-commit hook runs the import-linter Clean
  Architecture contracts.
- Azure OpenAI Bicep module (local auth disabled, parameterized model
  deployment) and keyless Entra ID chat auth via `DefaultAzureCredential`
  when no Azure OpenAI key is configured.
- Application Insights telemetry through the Azure Monitor OpenTelemetry
  distro, enabled by `APPLICATIONINSIGHTS_CONNECTION_STRING`.
- APM consumer manifest (`apm.yml`) and fail-closed policy (`apm-policy.yml`)
  for explicitly selected `lfr-ai/agent-kit` capabilities and native agent roles.
- `PR title` workflow: pull request titles must be Conventional Commits,
  because PRs are squash-merged with the title as the commit message.
- Azure Key Vault for every runtime secret, referenced by the Container App
  through a user-assigned managed identity that holds `AcrPull` and
  `Key Vault Secrets User` before the first revision.
- `Bicep validation` workflow (lint, build, build-params, format check with a
  checksum-pinned Bicep CLI) and `azure/iac/bicep/bicepconfig.json` linter rules.
- Terraform twin of the Azure deployment (`azure/iac/terraform`, azapi provider,
  same API versions as Bicep) with mocked `terraform test` plans, a
  `Terraform validation` workflow (fmt, validate, test, TFLint), an `iac`
  choice in the deploy workflow, Dependabot updates, and the agent-kit
  `terraform` APM profile.
- Optional Entra-protected API Management gateway,
  with streaming, per-caller rate limits, and Log Analytics diagnostics.
- Configurable LiteLLM deployments and fallbacks with provider-neutral errors
  and opt-in token/cost telemetry through the Core metrics port.
- `POST /summarize` REST endpoint: summarizes submitted transcript chunks via
  the existing LLM gateway. This activates the previously dormant summarizer
  service behind a real, mounted use case.
- Frontend UI built on shadcn/ui (Radix): app shell with sticky header,
  recording/template tabs, cards, loading states, destructive alerts,
  copy-to-clipboard toasts (sonner), and Inter Variable font.
- README: CI, CodeQL, coverage, and license badges.
- Added `CODE_OF_CONDUCT.md`, `.github/PULL_REQUEST_TEMPLATE.md`, and GitHub
  issue forms (bug report, feature request) to complete the repository's
  community-standards checklist.
- Added `SUPPORT.md` and an issue-chooser link to it.
- Declarative `.github/labels.yml` and `.github/rulesets/` (default-branch
  review and required checks, release-tag protection) to import into GitHub.

### Fixed

- Desktop capture converts device-native PCM to 16 kHz mono with pinned SoXR,
  keeps devices stopped while idle, and flushes delayed audio before final
  transcription. Source and frozen subprocesses use the correct launcher.
- The Windows executable wrote logs to `%TEMP%\logs` and looked for `.env`
  files in `%LOCALAPPDATA%`, because paths were resolved from its per-run unpack
  directory. It now logs to `%LOCALAPPDATA%\ekko\logs` and reads configuration
  only from the process environment.
- The dependency license policy (`[tool.pip-licenses]`) is now enforced. `task
  security`, CI, and the pre-commit audit run pip-licenses from `backend/`
  next to pip-audit, both pinned through the `audit` dependency group (now a
  default uv group). The license-guardian hook finds the project that declares
  the policy instead of running at the repository root, where it never checked
  anything. It now logs to `logs/copilot/license-guardian`, and the unused
  `bun` branch was removed. `uv sync` no longer passes the redundant
  `--all-extras --dev` flags.
- Agent hook audit logs (`logs/copilot/<guard>/guard.log`) roll over to
  `guard.log.1` at 1 MiB instead of growing without bound, and license-guardian
  entries record only the matched `uv` invocation rather than the whole shell
  command.
- The Azure README now says the image, not the IaC, sets the container host,
  port, audio, and logging defaults.
- Launching `ekko.exe` twice in quick succession no longer starts two servers
  that race for the port, where the loser failed with `WinError 10048`. The
  launcher claims the port with an exclusive bind before loading the app and
  hands that socket to uvicorn, so the second launch always reuses the running
  instance. The browser opens once the server has started. The release workflow
  renames the build output instead of copying it, so `dist/` keeps one executable.
- `generate_openapi.py` writes LF line endings with a final newline and skips
  the runtime log file, so regenerating the spec no longer dirties the tree.
- The summarizer sends the managed `summarizer_system` prompt instead of a
  hard-coded placeholder and fails closed instead of using an inline fallback.
- Agent hooks no longer block every Copilot tool call ("Denied by preToolUse hook
  (hook errored)"). All hooks run through the fail-open launcher
  `.agents/guard/run_hook.py` as portable single-string commands (no Claude-only
  `args` or `${CLAUDE_PROJECT_DIR}`) ending in `; exit 0`, so even a missing `uv`
  or Python cannot block tools; decisions travel as stdout JSON, and the
  agent-config guard enforces this.
  Copilot's JSON-string `toolArgs` are now decoded, and unreadable payloads are
  audited and skipped instead of denied.
- Root `.cz.toml` now owns the release version (`commitizen` provider), so `cz bump`
  runs from the repo root and bumps `backend/pyproject.toml`, `__version__`, and
  `frontend/package.json` together.
- PII redaction no longer leaks the last group of 4-group phone numbers
  (`+45 12 34 56 78`) or of card numbers, and each value is counted once.
- Corrected Windows packaging paths and native provider resources, with isolated
  executable smoke checks and explicit build-failure handling.
- Use a native transcript label so clicking it focuses the field and the Firefox
  accessibility audit runs without crashing.
- Desktop audio startup imported a nonexistent frames-per-buffer constant; the
  microphone and system audio servers now start and forward frames to STT.
- Suppress LiteLLM debug banners in the running app; the flag was previously
  set only by an unused container factory.
- Mask CPR numbers in finalized file, console, and routed Uvicorn logs, preserve
  disabled access logging, and suppress noisy loggers under both LiteLLM names.
- Forward development-server summary requests to the backend instead of Vite.
- Upgrade frontend runtime and test dependencies to patched releases, including
  React Router, Happy DOM, Storybook, and Vitest; migrate Biome configuration
  and align Playwright peer dependencies.
- Upgrade the shadcn CLI and use its supported component-diff command.
- Capture browser runtime errors before a single navigation and wait for the
  real prompt catalog, avoiding aborted requests from the WebKit test setup.
- `tools/conventions/check_magic_strings.py` used unparenthesized
  `except A, B:` clauses (valid only on Python 3.14+ via PEP 758), so it
  failed under older interpreters. Split them into separate `except` blocks
  and removed `continue-on-error` from the CI `magic-strings` job so it is a
  real blocking gate.
- `backend/scripts/generate_openapi.py`: moved a type-only `yaml.nodes.ScalarNode`
  import behind `TYPE_CHECKING` (ruff `TC002`).
- Frontend entry point imported `./app` while the tracked file is `App.tsx`,
  which broke the build on case-sensitive (Linux) CI runners.
- `ChatClient` narrows LiteLLM's stream/response union with one guard that
  raises `LLMError` for unexpected streams, keeping `ty` green on LiteLLM
  1.112; chat tests now use real `litellm.ModelResponse` objects.
- Prompt catalog requests use relative REST URLs and validate successful
  response bodies before exposing them to the UI.

### Security

- Bumped every SHA-pinned action to its latest release older than the 14-day
  cooldown, with exact version comments: `checkout` v7.0.1, `setup-python`
  v7.1.0, `setup-uv` v10.4.0, `upload-artifact` v7.0.2, `codeql-action`
  v4.39.5, `trivy-action` v0.36.0 (post tag-hijack release), `scorecard-action`
  v2.6.0, `azure/login` v3.1.0, and `sbom-action` v0.24.4.
- Moved write permissions in the release, security, CodeQL, and Scorecard
  workflows from workflow level to the job that needs them.
- Dependabot now also updates frozen pre-commit hook revisions, groups uv
  security updates, and uses valid `build(deps)`/`ci(deps)` commit prefixes;
  dropped the unused `docker-compose` entry.
- CI's security job and `task security` now run `bun audit`; dropped two stale
  `pip-audit` ignores that no longer match any locked dependency.
- Resolved all Dependabot security alerts on backend: upgraded `uv` to 0.13.14,
  `certifi` to 2026.11.20, `aiohttp` to 3.14.5, `filelock` to 4.3.3,
  `litellm` to 1.112.3, `msgpack` to 1.2.4, `virtualenv` to 21.16.0,
  `setuptools` to 84.2.1, and `opentelemetry-api` to 1.45.3; tightened
  `litellm`, `opentelemetry-api`, and `setuptools` lower bounds in
  `backend/pyproject.toml` to enforce patched versions on future lockfiles.
- The frontend summarize client validates the response shape at runtime, as the
  prompt catalog client does, instead of casting untrusted JSON; both share a
  `readErrorDetail` helper for error responses.
- The Container Apps environment (Bicep and Terraform) now uses the
  `azure-monitor` log destination with an `allLogs` diagnostic setting to Log
  Analytics, instead of reading and storing the workspace shared key.
- Codecov uploads authenticate with OIDC from an upload-only job that runs no
  project code; the `CODECOV_TOKEN` secret is no longer needed.
- PII anonymization is now mandatory before any text reaches the LLM gateway.
  `SummarizerService` runs every chunk through the PII policy first and fails
  closed (`PIIPolicyViolationError`, HTTP 422) instead of ever forwarding raw
  text.
- Updated vulnerable backend runtime dependencies, including `aiohttp` 3.14.5,
  LiteLLM 1.112.3, and OpenTelemetry 1.45.3; Strawberry GraphQL, graphql-core,
  and Mako dropped out of the dependency tree.
- Pinned the dependency supply chain end to end. Backend runtime dependencies
  are exact (`==`) like the dev tools, and `[tool.uv] required-version` matches
  CI. `bunfig.toml` adds `exact` and a 3-day `minimumReleaseAge`, and every base
  image in `docker/Containerfile` and `.devcontainer/Containerfile.dev` is pinned
  by tag and `sha256` digest, as literal `FROM` lines so Dependabot can bump them.
- CI passed the uv pin as `uv-version`, which `astral-sh/setup-uv` ignores; it
  now uses `version: "0.13.14"`. The devcontainer base tag `1-3.14-bookworm` no
  longer exists and is now `3.3.4-3.14-bookworm`.
- Pinned every third-party GitHub Action across all workflows to an immutable
  commit SHA (with a version comment), closing a supply-chain tag-mutation gap.
- Renamed the default branch to `main` and aligned every workflow, hook, badge,
  and doc reference with it.
- Dependabot auto-merge now mirrors agent-kit (`dependabot-auto-merge.yml`):
  it runs after `CI` succeeds, approves only the tested Dependabot-authored
  commit, skips major bumps, and refuses to arm unless `main` requires the new
  `Dependency changes` check (`dependency-review.yml`).
- `All checks passed` now fails when any required CI job is skipped or
  cancelled instead of passing silently.
- Rulesets, CodeRabbit (assertive profile, agent-config mirrors filtered), and
  Codecov (90% patch target) are aligned with agent-kit.
- Added a tag-triggered `release.yml` workflow that builds the Windows EXE and
  publishes SHA256 checksums, an SPDX SBOM, and a GitHub build provenance
  attestation (SLSA, via Sigstore/OIDC) alongside the GitHub Release. Code
  signing is intentionally not wired up yet (no certificate available); the
  workflow documents the exact plug-in point for one.

### Changed

- CI's Linux backend and frontend gates now call agent-kit's reusable
  `delivery-python-ci.yml` (`task ci:backend`) and `delivery-bun-ci.yml`
  (`bun run check`) at a pinned commit, replacing five hand-rolled jobs.
  `go-task-bin` is locked in the backend dev group for that contract.
  Terraform validation calls agent-kit's `delivery-terraform-check.yml`.
- The PR title check mirrors agent-kit: `pull_request` plus the locked
  `cz check`, replacing a third-party action on `pull_request_target`.
  CodeQL also scans GitHub Actions workflows.
- Standardized EKKO branding across the UI, API metadata, managed prompts,
  tooling, and docs; renamed the base domain exception to `EKKOError`.
- Simplified recording-page copy and removed the character counter, promotional
  privacy badge, and redundant summary description. Clarified the AI disclaimer.
- The desktop UI records audio, shows live transcription, and generates a final
  summary on completion. A summary-format template replaces the prompt browser.
- The UI uses one light theme without theme or GitHub buttons and shows an AI
  accuracy disclaimer.
- OpenTelemetry instruments and the `MetricsPort` adapter moved into the
  `ekko.infrastructure.telemetry` package. LLM metrics use the
  `opentelemetry-semantic-conventions` attribute keys (`gen_ai.operation.name`,
  `gen_ai.token.type`, `error.type`), and failed requests report
  `error.type=LLMError`. The semconv package is now a direct, exact-pinned
  dependency.
- CORS allows only the local frontend origins with `GET`/`POST`, the
  `Content-Type` and `X-Request-ID` request headers, and no credentials; it
  exposes `X-Request-ID` so browser clients can read it. `GET /prompts` now
  documents its 503 `Prompt service error` response in OpenAPI.
- The `ekko.cli.evaluator` CLI keys prompts by the `Prompt` enum and returns
  typed `BacktestMetadata`/`PromptVersion` dataclasses. The evaluator and
  prompts CLIs exit with status 1 and a one-line message on any `EKKOError`,
  and `send_tcp` does the same on connection errors; `send` is keyword-only.
- `infrastructure/clients/chat.py` is renamed `chat_client.py` to match the
  `ChatClient` class and its `chat_router.py` sibling. The Azure Speech audio
  format uses the core `SampleRate` and `AudioChannel` enums, and the STT
  factory no longer swallows construction errors.
- Frontend layer boundaries are enforced by Biome `noRestrictedImports`
  overrides instead of the custom `scripts/check-architecture.ts` script.
  Biome also enforces `noDefaultExport`, `noImportCycles`, `noNonNullAssertion`,
  and a three-parameter limit.
- Stricter frontend `tsconfig`: `noUnusedLocals`, `noUnusedParameters`,
  `noImplicitOverride`, and `noPropertyAccessFromIndexSignature`. Vite uses
  `strictPort` and hidden source maps.
- Frontend naming follows the kris conventions: module-private helpers are
  `_`-prefixed (`_request`, test and story helpers),
  types are never prefixed, and the composition-root constant in
  `bootstrap.tsx` is `_ROOT_ELEMENT`. The full-stack
  Playwright spec reads the backend URL from the config `metadata` instead of
  duplicating its default port.
- Frontend unit tests are flat under `tests/unit/`. `src/vite-env.d.ts` is
  renamed to `src/env.d.ts`.
- PII detections are typed with the `PIIEntityType` enum. `PIIPattern.entity_type`, `PIIMatch`
  fields and `PIIAnonymizer(enabled_types=...)` now take enum members instead of free strings.
  The evaluator and prompt CLIs dispatch through argparse `set_defaults(handler=...)`, and the
  evaluator now requires a subcommand instead of crashing. Audio-sender connection failures
  catch `OSError` only.
- Domain values typed as enums and errors raised through the custom hierarchy: `PIIPolicyProfile`
  (`EKKO_PII_POLICY_PROFILE` now rejects unknown values at startup),
  `LLMOperation` for GenAI metrics, and `ASGIScopeType`/`ASGIMessageType` for the middleware.
  `PIIPolicyOutcome.raise_for_errors()` is the single fail-closed point for the PII route and the
  summarizer, and invalid chat fallbacks raise `ConfigurationError` instead of `ValueError`.
- Ruff config aligned with agent-kit: excludes the APM-installed skill projections, bans relative
  imports, keeps the default exclusions, and drops per-file ignores that never fire. Lint and format
  gates now also cover `.devcontainer/` scripts.
- Frontend restructured to mirror the kris reference frontend:
  - One zod-validated `apiClient` in `infrastructure/api/client.ts`, using `zod/mini` to keep the
    bundle under 500 kB. It throws `ApiClientError` carrying `status`, and times requests out with
    `AbortSignal.timeout`.
  - The prompt and summarize sections are now `presentation/components/*-panel.tsx`, so `pages/` holds only `HomePage`.
  - Layer folders export through `index.ts` barrels.
  - The QueryClient is created in `bootstrap.tsx`.
- The prompt catalog client accepts a missing `version` or `content`, as the OpenAPI schema allows; it previously rejected these as invalid.

- Module-local constants are private and unannotated (Hard Rule 5): the
  agent-config guard's path and registry constants and the evaluator's
  `_DEFAULT_BACKTEST_PREFIX`.
- Every `# noqa` names one rule and gives a reason, in agent-kit's
  `# noqa: CODE - reason` style; the file-wide `# ruff: noqa` is gone. The
  Python conventions rule documents this under "Lint Suppressions".
- Every Bicep output has a `@description`, worded like its Terraform twin. The
  Application Insights connection string is a `@secure()` output, matching
  Terraform's `sensitive = true`.
- Developer workflow mirrors agent-kit: `task install` is now `task bootstrap`
  and checks that uv and Bun are installed. `task check` is the fast inner loop:
  it formats, lints, type-checks, then runs fast unit tests in parallel, last
  failures first. Backend suites run on pytest-xdist. New tasks: `task commit`
  and `task version:preview`.
- Frontend scripts are named after their suites. `test:browser` runs mocked
  Playwright journeys, `test:e2e` runs full-stack journeys, and
  `playwright:install` installs the browsers. `format` also applies Biome's safe
  fixes and sorts imports, replacing `lint:fix`.
- FastAPI 0.166 and Starlette 1.10. Tests use the `httpx2` transport that
  Starlette's `TestClient` now expects.
- Response-model validation failures return the distinct
  `RESPONSE_VALIDATION_FAILURE` detail instead of the generic internal error.
- Request-failure log records carry `http_status` and `error_type` instead of
  the raw URL path; method and route stay on the correlated `ekko.access`
  record. Transcript-emission failures log only the exception type, so
  transcript text never reaches the logs.
- The test suite disables file logging (`EKKO_LOG_TO_FILE=false`), so
  intentional failure scenarios no longer pollute `backend/logs/ekko.log`.
- The tool guardian audits only denied and skipped calls, keeping
  `logs/copilot/tool-guardian/guard.log` small and decision-focused.
- Container image aligned with the reference service image: native-platform
  cached SPA build with source maps stripped, OCI `version`/`revision` labels
  fed by the deploy workflow, bytecode precompiled, no extra apt layer, and the
  SPA served from `/app/static`.
- Devcontainer lifecycle scripts are now Python (`post_create.py`,
  `post_start.py`); the script policy is Python or PowerShell only.
- Redocly config comments describe the Azure deployment's upstream Entra auth.
- Azure IaC no longer repeats the host, audio, and file-logging settings the
  container image already sets.
- Frontend entry follows the standard layered layout: `src/app.ts` imports the
  `src/bootstrap.tsx` composition root, which wraps the app in a
  `react-error-boundary` `ErrorBoundary` with a shadcn fallback and injects the
  API functions into `presentation/pages/home-page.tsx` (exported from a pages
  barrel). `index.html` gains a `<noscript>` message.
- Pytest uses `--import-mode=importlib` and keeps only failed-test temp dirs;
  ruff formats code in docstrings; `.editorconfig` Python width matches ruff
  (88); pre-commit hooks default to the `pre-commit` stage; the transcript card
  title is an `h2` like the other cards.
- `POST /summarize` now fails closed with the same 503
  `PII anonymization unavailable` error as `POST /pii/anonymize` when the strict
  PII policy rejects input (previously a generic 422).
- Typed API contracts: `StreamResponse.status` is a `started`/`paused` enum and
  `HealthResponse.details` is a typed `HealthDetails` object; the audio-streamer
  IPC protocol uses `StreamCommand`/`StreamReply` enums instead of string literals.
- Every workflow checkout sets `persist-credentials: false`; the release
  workflow no longer restores uv/Bun caches.
- EKKO is single-instance by design. `task build:exe` produces one onefile
  `backend/dist/ekko.exe` with the API and UI bundled instead of a `dist/ekko/`
  folder, and releases ship that executable directly. Launching it while an
  instance is already listening reuses the running server (and opens the browser)
  instead of starting a second one; the first launch opens the browser only once
  the port is listening. Container Apps runs `maxReplicas: 1`; transcripts fan out
  in-process, and cloud rate limiting stays at the API Management edge.
- OpenAPI tags come from the `APITag` enum, the document version from
  `ekko.__version__`, and the license uses its SPDX `identifier`.
- Port modules renamed to `chat_port.py` and `metrics_port.py` per the
  role-suffix naming rule.
- `generate_openapi.py` serializes `create_app().openapi()` directly.
- Bicep moved to `azure/iac/bicep/`; the APIM policies in `azure/iac/policies/`
  are shared with Terraform.
- The OpenAPI document lists one relative server (`/`) and no longer claims
  desktop-only auto-authentication.
- The Azure Speech STT adapter uses the typed SDK classes and bound callback
  methods directly, replacing the `getattr`/`Protocol` reflection helpers.
- The summarize page gains a keyboard-shortcut hint, a Clear action, a
  character count, and a copied-state indicator.
- Aligned with the agent-kit checkers. Backend changes: Python is pinned to
  `==3.14.*`, dev tools are exact-pinned, `ApiRoute` is now `APIRoute`, and
  the prompt clients and port modules have new names. Tooling changes: frontend
  dependencies are exact-pinned, CI uses `uv run --locked`, and pre-commit revs
  and the devcontainer feature are pinned by SHA or digest.
- Azure deployment is Azure-OpenAI-only and keyless: the Container App's
  managed identity holds `Cognitive Services OpenAI User` and containers run
  stateless.
- Container Apps deployment follows build-once/deploy-by-digest: an
  environment-free `build` job pushes and attests the image, and the `deploy`
  job `needs` it and rolls forward to that digest without rebuilding. GitHub
  Actions is the only CI/CD system; CI guidance no longer refers to Azure
  Pipelines.
- Azure IaC: API versions are current; the Container Apps environment uses a
  Consumption workload profile; dev/prod parameter files extend a shared
  `base.bicepparam`; production no longer sets `publicNetworkAccess: Disabled`
  without the private networking needed to reach those resources.
- Conventions sweep: narrating comments removed in favour of "why" comments,
  shared `MAX_IPC_MESSAGE_BYTES` and `pyaudio.paInt16` replace duplicated magic
  numbers, `ApiRoute.METRICS` names the metrics route, `APP_ROOT` is `Final`,
  and `generate_openapi.py` follows the typed-docstring and private-constant rules.
- Package ownership: backend application tests, API generation, and executable
  packaging live under `backend/`; frontend documentation and isolated Vitest
  configuration live under `frontend/`. Python tool configuration (`ruff.toml`,
  `ty.toml`, `pytest.ini`, `.python-version`) lives only in `backend/`; the
  agent-config validator and its tests live in `.agents/guard/`.
- The import-linter architecture contract runs as a backend unit test
  (`tests/unit/test_architecture.py`) instead of a separate script, hook, and
  CI job. VS Code settings use ty and Biome and point at `backend/` configs.
- Developer tasks use locked environments; explicit backend, frontend, and
  integrated end-to-end entrypoints share the same local and CI checks.
- Ruff runs with `preview` plus `explicit-preview-rules` and formats docstring
  code, matching the `lfr-ai/agent-kit` reference configuration.
- Pre-push runs backend and repository test suites as separate hooks, and
  pre-commit validates workflows, Dependabot, Taskfile, and Codecov schemas.
- Coverage omits the Windows-only `pyaudiowpatch` device modules that cannot
  import on the Linux coverage runner.
- Container and Azure deployments use runtime-injected configuration, stdout
  logging, disabled desktop audio, and explicit writable SQLite paths. Local
  Compose publishes only on loopback and retains data in a named volume.
- Azure deployment forwards chat/Langfuse environment settings, rejects partial
  Langfuse credentials early, and rolls forward to the pushed image digest.
- **Breaking:** rename `EKKO_LLM__*` to `EKKO_CHAT__*` in local env files and
  deployment secrets/settings; the backend uses chat-named settings and routing.
- Prompt consumers resolve a versioned Core value object instead of raw text.
  Templates use Langfuse `{{variable}}` syntax; republish existing managed
  templates. Prompt publishing accepts `--message` for version-history notes.
- `.vscode/tasks.json` and `launch.json` are thin wrappers around Task targets
  and the app entry points; `task install` also installs the pre-commit hooks.
- **Configuration refactoring:** Migrated from per-environment configuration
  classes (`.env.dev`, `.env.prod`) to a single, environment-driven `AppConfig`
  with nested settings using `EKKO_<FACET>__<FIELD>` naming convention and
  `env_nested_delimiter="__"`. Removed `.env.dev` and `.env.prod` files; both
  local development and container/cloud deployments now load configuration
  purely from environment variables. Per-environment defaults (log level,
  PII policy profile, prompt versioning) are injected
  by the deployment infrastructure (Azure IaC) at container runtime.
- **Environment variable renames:** All configuration variables now follow the
  nested facet pattern. Key renames include:
  - Server: `EKKO_HOST` → `EKKO_SERVER__HOST`, `EKKO_PORT` → `EKKO_SERVER__PORT`;
    browser launch uses `EKKO_SERVER__OPEN_BROWSER` for the packaged app.
  - Chat: `EKKO_OPENAI_API_KEY` → `EKKO_CHAT__OPENAI_API_KEY`, `EKKO_AZURE_OPENAI_*` → `EKKO_CHAT__AZURE_OPENAI_*`, etc.
  - Speech: `EKKO_AZURE_SPEECH_*` → `EKKO_SPEECH__*`
  - Audio: `EKKO_DISABLE_AUDIO` → `EKKO_AUDIO__DISABLED`, `EKKO_AUDIO_*` → `EKKO_AUDIO__*`
  - Database: `EKKO_DATABASE_PATH` → `EKKO_DATABASE__PATH`
  - Prompts: `EKKO_PROMPT_*` → `EKKO_PROMPTS__*`
  - Redis: `EKKO_REDIS_URL` → `EKKO_REDIS__URL`
- **Removed obsolete configuration variables:** `EKKO_SENTRY_DSN`, `EKKO_RAG_*`,
  `EKKO_DUCKDB_*`, `EKKO_POSTGRESQL_*`, `EKKO_DATABASE_BACKEND`, `EKKO_GRAFANA_*`,
  `EKKO_OTEL_*` (observability infrastructure no longer in use).
- **New configuration variable:** `EKKO_LOG_TO_FILE` (default `true` for local
  dev; containers set `false` to log only to stdout/stderr).
- Container defaults baked into image: servers bind to `0.0.0.0`, audio disabled,
  logs to stdout/stderr. Proxy trust is configured by the deployment.
- `EKKO_LOG_LEVEL` accepts only level names (`DEBUG`..`CRITICAL`), validated at
  startup; numeric values are rejected.
- The summarizer model comes from `EKKO_CHAT__DEFAULT_DEPLOYMENT` (default
  `gpt-4.1-mini`, matching the model the Azure IaC deploys) instead of a
  hard-coded name.
- `POST /pii/anonymize` failures return the standard 503 detail
  `PII anonymization unavailable`, documented in the OpenAPI contract.
- Azure STT and audio capture raise `ConfigurationError`, `STTError`, and
  `AudioDeviceError` instead of `RuntimeError`/`TypeError`.
- README rewritten for open-source readers: motivation, data-flow diagram,
  API table, development commands, and project status.
- Split LiteLLM provider-argument building in the chat client into focused
  helpers so `task check` passes its complexity gate; behavior is unchanged.
- Ruff now enforces `PLR2004` (no magic values) outside tests; the agent-config
  guard and magic-string checker use named constants instead.
- Migrated the backend runtime and toolchain to Python 3.14 while preserving all
  locked dependency versions.
- Standardized transparent aliases on PEP 695 syntax and documented when to use
  aliases, `NewType`, validated value objects, typed mappings, and protocols.
- Moved GraphQL database readiness behind a core port and application service;
  presentation no longer imports SQLAlchemy.
- Added backend and frontend architecture checks to local quality gates and
  strengthened presentation framework-import enforcement.
- Repaired and automated the Windows frozen-app launch, health, bundled-UI, and
  cleanup smoke test.
- Strengthened agent customization validation for runtime, typing, architecture,
  MCP transport, and prohibited command-policy drift.
- Replaced mypy with ty for type checking.
- Consolidated quality gates (`task check`, `task verify`).
- Updated pre-commit hooks (hadolint, architecture boundary validation).
- Standardized on `fastapi.status` constants for HTTP codes.
- Rewrote `docs/modernization-roadmap.md` as a concise, human-readable roadmap.
- API errors now come from one `StandardErrorDetail` enum: every error body is
  `{"detail": "..."}` with a fixed message, so `PromptNotFoundError` answers
  `"Prompt not found"` instead of echoing the exception text. Route-raised
  HTTP errors are logged; request-validation logs list field locations and
  error types but never input values; rate-limit rejections send `Retry-After`.
- OpenAPI now documents the real error bodies per route (named examples per
  status) instead of a nonexistent `error_code` field.
- Redocly CLI 2.85.0 with a commented `redocly.yaml` (named `ekko@v1` API,
  `recommended` rules, telemetry off).
- Container files follow the reference comment style. The app image declares
  `EXPOSE 8000`, the devcontainer installs Task from a checksum-verified
  release instead of a piped install script and builds from `.devcontainer/`
  with its own `.dockerignore`, and the unused `docker/.dockerignore` is gone.
- `PromptError` is a core `EKKOError` and maps to `503 Prompt service error`;
  core value objects narrow input with `TypeIs` guards.
- `ChatClient` shares one timing/error/metrics context manager across `chat`,
  `achat`, and `achat_structured`; cost tracking is a constructor argument.
- `.jscpd.json`, `.editorconfig`, `.yamllint.yaml`, and
  `.markdownlint-cli2.yaml` follow the agent-kit layout: short inline
  comments, `.gitignore`-driven exclusions, and no redundant ignore lists.
  Bun is the only JavaScript runtime prerequisite.
- Module-internal constants in the prompt clients, prompt settings, and
  evaluator CLI are now private and untyped, matching the other settings facets.

### Removed

- Unused frontend dev dependencies `fast-check` and `@fast-check/vitest`; no
  test imported them, and they pulled two fast-check majors into the lockfile.
- Unused code: the `keyboard` backend dependency, `Environment.DEV`/`STAGING`,
  `ChatProvider.OTHER`, `RecognitionMode`, `PIIPolicyErrorCode`, `PIIMatch.score`,
  and the unused shadcn `badge`, `kbd`, `switch`, and `tooltip` primitives with
  the app-wide `TooltipProvider`.
- The unused `http_retry` policy, the never-wired Azure Speech `output_queue`
  and `emit_interim` options (with their interim-result handler), and the empty
  `application/handlers` package.
- `azure/scripts/deploy.azcli`, an unreferenced Bash script that duplicated the
  GitHub deployment workflow and ignored its digest pinning and Terraform option.
- Unreferenced `backend/scripts/run_device_probe.py`, the dead
  `ensure_logs_dir` integration fixture, and the redundant integration
  environment fixture.
- Dead `shellcheck` CI job, pre-commit hook, devcontainer package, and editor
  extension (no shell scripts remain), and the unused Redocly
  `no-server-example.com` rule.
- Unused `ekko.TITLE` and `ekko.SUMMARY` package constants.
- `ChatClient(track_costs=...)`, which production never enabled. Token usage is now
  always recorded when a metrics port is wired; cost is a best-effort estimate
  that never fails a request for an unpriced deployment.
- Unused `ChatModel` enum; `EKKO_CHAT__DEFAULT_DEPLOYMENT` is a free-form deployment
  name, so only its default is kept as a private constant.
- `frontend/src/main.tsx` and `frontend/src/App.tsx`, replaced by
  `app.ts`/`bootstrap.tsx` and `HomePage`.
- Unused `conversational_system` prompt, `ConversationSummary` and
  `IntentClassification` value objects, and the unused async/structured chat
  methods (`achat`, `achat_structured`) on the chat port and client.
- Redis and every multi-replica component: `EKKO_REDIS__URL`, the `redis` and
  `slowapi` dependencies (the limiter was never applied to a route), the Redis
  Pub/Sub transcript relay, the `GET /ready` endpoint and readiness service, the
  Compose `redis` service, and Azure Managed Redis in Bicep and Terraform.
  Remove `EKKO_REDIS__URL` from existing `.env` files. Container probes use
  `/health`.
- The unused `QueueManager` and its always-skipped transcript-bridge test.
- Leftover Bandit `# nosec` comments.
- The unused `TranscriptPort` and `TranscriptionInfo` Core symbols.
- The unused SQLite/SQLAlchemy/Alembic persistence layer (`EKKO_DATABASE__PATH`,
  `db:*` tasks, ORM models, migrations, test factories) and the dormant entity,
  mapper, domain-event, and chat-chain modules; the backend is now stateless.
- Raw OpenTelemetry exporter dependencies (replaced by the Azure Monitor distro)
  and the LLM API-key Bicep parameters and Key Vault secrets.
- Unused backend test scaffolding (`tests/fixtures/`, `tests/utils/`,
  `tests/mocks/`) and unused module loggers.
- OpenSpec and GitNexus workflows, skills, commands, MCP wiring, and generated
  indexes; executable tests and focused documentation replace those toolchains.
- Root `tools/`, `scripts/`, `tests/`, and `postman/` directories, the
  module-docstring checker (Ruff `D100` covers it), and the unused zsh
  installer.
- The APM starter's optional graph/spec workflow bundle; explicitly selected
  agent-kit packages prevent it from being installed again.
- The redundant tox wrapper; Task is the single Python task entrypoint.
- Root-level duplicates of backend-owned files (`ekko.spec`, `bandit.toml`,
  `build_exe.ps1`, `run_device_probe.py`, `generate_openapi.py`); the
  `backend/` copies are canonical, and the root keeps only repository tooling
  (`tools/`, `scripts/security/`, `scripts/install/`) and its tests.
- Unused frontend dependencies `react-router`, `zustand`, and the individual
  `@radix-ui/*` packages (shadcn now uses the unified `radix-ui` package).
- GraphQL and Strawberry, Caddy, the unused Matomo service, and the Storybook
  workbench. Prompt browsing now uses `GET /prompts`; remove obsolete
  `EKKO_GRAPHQL__*` values from existing dotenv files and deployments.
- Lychee and Typos checks; stale runtime/cache exclusions were consolidated in
  `.gitignore`.
- Environment overrides for internal behavior: `EKKO_DEBUG`,
  `EKKO_SERVER__RELOAD`, `EKKO_GRAPHQL__ALLOW_GET_QUERIES`,
  `EKKO_LLM__TRACK_COSTS`, and `EKKO_AUDIO__STREAMER_TCP_SERVER_MODULE_PATH`,
  `EKKO_AUDIO__FORMAT`, `EKKO_AUDIO__FRAMES_PER_BUFFER`,
  `EKKO_AUDIO__MAX_READ_BYTES`, `EKKO_AUDIO__WAIT_TIMEOUT_SECONDS`.
  Delete these keys from existing `.env`/`.env.local` files before starting.
  Use `task dev:backend` for reload. Audio enablement, TCP port, and hardware
  channel count remain configurable.
- `EKKO_SPEECH__RECOGNITION_MODE`: speech recognition always runs continuously.
  Delete the key from existing dotenv files.
- Unused root `.coveragerc` (`backend/.coveragerc` is the single coverage config)
  and the dead `LLMRouter` module superseded by `ChatRouter`.
- Retired the naming generator and prompt version-set manifests. The prompt
  catalog exposes `selector`; see the [migration notes](backend/README.md#prompts).
- The root `registry/` naming registry; its route paths now live in the
  `ApiRoute` enum.
- `tasks/`, `scripts/verify-*`, `scripts/test-local.sh`, and
  `scripts/bootstrap-uv.sh`. The Taskfile is now one file with 24 tasks
  (was 126); granular lint, tool-status, Commitizen, Terraform, `docker:down`,
  `test:e2e:backend`/`test:e2e:frontend`, and cleanup wrappers are gone because
  pre-commit, CI, `test:all`, `test:e2e`, or the underlying CLIs cover them.
  Taskfile `dotenv` loading and the Windows-only Bun install workaround are gone
  too. `task test:e2e` now runs only the Playwright journeys.
- Redundant VS Code entries: the `verify`/`install` and per-suite test tasks
  (run them from the terminal), the "current file" launch config, the separate
  Vite/Chrome launch configs (now one `serverReadyAction` config), and
  default-valued `justMyCode`/`EKKO_ENVIRONMENT` keys. Tasks use the plain
  `shell` form.
- Dead handler/DTO code (unused conversation placeholders).
- Stale docs references.
- Unused `DeploymentTarget`/`FeatureFlag` enums, the unused
  `PathSettings.interaction_dir_path`, and the stray root
  `TERRAFORM_VALIDATION_FINAL.txt` report.
- Unused `PromptNotFoundError`/`PROMPT_NOT_FOUND`, the duplicate
  `ai.prompts.PromptRegistryError`, and the pass-through audio streamer factory.
- The Lychee link checker (CI `links` job, pre-commit hooks, `.lychee.toml`)
  and the typos spell checker (pre-commit hook, dev dependency, `.typos.toml`).
- Unused enums (`STTProvider`, `AudioFormat`, `BitDepth`, `LogLevel`,
  `SortOrder`, `QueueName`) and the custom `ParseableEnum` base; enums are
  plain `StrEnum`/`IntEnum`.
- The stale, unconfigured `frontend/storybook-static/` build output
  (`storybook-static/` is now gitignored).
- Unused Storybook and `@vitest/browser` dev dependencies; Storybook stays an
  opt-in agent-kit catalog entry.
- Stale Dev Container port publishing (`5173`, Storybook `6006`);
  `devcontainer.json` forwards the backend (8000) and Vite (3000) ports.
- Dead root `app`/`client` test fixtures, no-op `type: ignore` comments, and
  placeholder settings property tests (replaced by a real port-range property).

## [0.1.0] - 2026-05-02

### Added

- Initial project setup.
- Clean Architecture implementation (core, application, infrastructure, presentation).
- AI components (CrewAI HMAS, PII anonymization, LangChain, OpenAI).
- Backend stack (FastAPI, Strawberry GraphQL, SQLAlchemy + SQLite, Alembic).
- Frontend stack (React 19, TypeScript, Vite 6, shadcn/ui, Tailwind CSS v4, Zustand, TanStack Query).
- Testing infrastructure (pytest, Hypothesis, Vitest, React Testing Library, Playwright).
- Development tools (Taskfile, uv, Bun, pre-commit hooks).
- Documentation (architecture overview, contributing guidelines, security policy).
- Provider authentication errors now produce the safe service-error response
  instead of leaking provider details into an internal-error log chain.
