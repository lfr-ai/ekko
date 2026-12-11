# Project Facts — Ekko

Project-specific overlay for the portable agent configuration.

## Identity

- Project shape: `full-stack`
- Backend package/source root: `ekko` / `backend/src/ekko`
- Frontend package/source root: `frontend` / `frontend/src`
- Environment-variable prefix: `EKKO_`
- Agent portability tokens: `ekko`, `lfr-ai`

## Toolchain

- Backend package manager/task runner: `uv` + Task
- Frontend package manager: Bun (`frontend/package.json` pins the version)
- Main commands: `task bootstrap`, `task dev`, `task check`, `task test`,
  `task lint`, `task lint:api`, `task typecheck`, `task security`,
  `task pre-commit`, `task commit`, `task agent-config:validate`

## Architecture

- Backend dependency flow: `config → core → {ai | infrastructure} → application → presentation → composition → cli`
- Frontend dependency flow: `domain → infrastructure → application → presentation`; `lib` is shared
- Composition roots: `ekko.composition.app_factory:create_app` and `frontend/src/bootstrap.tsx`
- Boundary contracts: `core/ports` and REST/OpenAPI

## Ubiquitous language

- **Transcript** — timestamped speech-to-text text emitted by an audio source.
- **Conversation** — an ordered interaction containing messages and transcripts.
- **Prompt version** — identifier for the content resolved by the configured prompt source.
- **PII policy** — profile controlling anonymization before text crosses an AI boundary.

## Package ownership and tests

- `backend/` owns Python source, tests, migrations, runtime dependencies,
  backend scripts, and executable packaging. `frontend/` owns UI source,
  browser tests, frontend tooling, and Bun dependencies.
- Root configuration is orchestration only (Taskfile, pre-commit, CI, agent
  config). Python tool config (`ruff.toml`, `ty.toml`, `pytest.ini`,
  `.python-version`) lives in `backend/`; `.agents/guard/` validates agent config.
- `task test` is the fast unit gate; `task test:all` runs every Python and
  frontend component test; `task test:browser` runs mocked Playwright journeys
  (`frontend/tests/browser/`) and `task test:e2e` runs full-stack journeys
  against the real backend (`frontend/e2e/`).
- Architecture and decisions live in `docs/`; executable tests describe behavior.

## Agent packages (APM)

- Shared agent capabilities come from `lfr-ai/agent-kit` through APM:
  `apm.yml` pins the generated `fullstack`, `ai`, `bicep`, and `terraform` profiles at a
  release tag. The `starter-*` profiles are avoided because they add the
  graph/spec workflow bundle; `apm-policy.yml` allowlists only this closure and
  its MCP servers (fail-closed).
- MCP manifests (`.mcp.json`, `.vscode/mcp.json`, `.claude/mcp.json`) mirror
  the server pins declared by those packages, minus
  `storybook` (opt-in catalog) and `azure` (provided by the Azure MCP editor
  extension). Bump them together with the agent-kit tag.
- Install: `apm install --target copilot,claude --no-trust-bin`; audit:
  `apm audit --ci --policy ./apm-policy.yml`. Commit `apm.yml` and
  `apm.lock.yaml`; never hand-edit the lock or copy package files manually.
- Without a global install, run APM as `uvx --from apm-cli==0.35.1 apm ...`.
- Validate the local policy explicitly with
  `apm policy status --policy-source ./apm-policy.yml --check`; an unqualified
  policy-status command discovers organization policy, not this local file.
- Install requires the pinned agent-kit tag (`v0.1.0`) to be published. The
  profiles pin their bundles at that tag too, so a commit-SHA pin in `apm.yml`
  still fails on the transitive refs; generate `apm.lock.yaml` after the tag exists.
- agent-kit's `platform-kit-runtime` Python package is not adopted: it is
  unpublished, and ekko keeps its own logging, problem-details, and middleware.

## Data and persistence

- None: the app is stateless. Transcripts and summaries live only in the
  request and browser. It runs as a single instance (one onefile `ekko.exe`
  locally, one Container Apps replica), so transcript fan-out stays in-process.

## CI and deployment

- CI: `.github/workflows/`
- Deployment: Azure Container Apps defined twice under `azure/iac/` — Bicep in
  `bicep/` and an equivalent azapi Terraform module in `terraform/`, sharing the
  APIM policies in `policies/` (keyless Azure OpenAI, Application Insights, Key
  Vault, single replica). Change both together; local desktop packaging uses
  PyInstaller

Keep procedures in skills, behavior in specs, operational detail in focused docs,
and transient discoveries in repository memory.
