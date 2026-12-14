# Roadmap

EKKO is a local desktop tool today, not a hardened public service. This page
tracks what's shipped, what's in progress, and what's deliberately out of
scope.

EKKO supports desktop use and a containerized API/UI deployment on Azure
Container Apps. The API has no built-in multi-user authorization: keep ingress
private or enforce identity at the gateway. See [SECURITY.md](../SECURITY.md)
and the [Azure guide](../azure/README.md). Durable cloud conversation storage
is not implemented.

## Done

- Backend and CI on Python 3.14, dependency versions unchanged.
- Full-scope lint (`ruff`) and type checking (`ty`) pass across production
  code, tests, and tools — no suppressions.
- Clean Architecture enforced on both backend (import-linter) and frontend
  (a dependency checker).
- Frontend on a single Bun lockfile with reproducible installs; strict
  TypeScript, Vitest, Storybook, and the production build all pass.
- Prompt browsing uses REST/OpenAPI; the unused GraphQL transport has been
  removed.
- Agent/skill configs (Copilot, Claude, MCP) validated for schema and parity.
- `POST /summarize` activates the previously dormant summarizer: every chunk
  is anonymized before it reaches the LLM gateway, and a policy violation
  fails closed instead of leaking raw text (see [SECURITY.md](../SECURITY.md)).
- Desktop recording controls, live transcription, and a final summary after
  stopping are wired into the frontend. A summary-format template replaces the
  prompt-catalog UI; managed system prompts remain server-owned.
- Tag-triggered release pipeline (`.github/workflows/release.yml`) builds the
  Windows EXE, publishes SHA256 checksums, an SPDX SBOM, and a SLSA build
  provenance attestation alongside the GitHub Release.

## In progress

- **Persistence** — EKKO is stateless by design; the unused SQLite/Alembic
  layer was removed. Conversation history needs a deliberate datastore
  decision (for example Azure Cosmos DB or PostgreSQL) before it is added.
- **Conversation history** — recordings and summaries are transient; no history
  is persisted. Remote browser audio capture is not implemented.

## Planned

- Dependency upgrades in small batches (Vite, TypeScript, Vitest), each
  reviewed and gated on its own.
- Code-signing (Authenticode/EV certificate) for the Windows EXE release —
  needs a purchased certificate; `release.yml` documents the exact plug-in
  point for it.
- Ongoing removal of dormant code as each area is touched.

## Design principles

EKKO aims for the smallest system that's honest about its limits, not maximum
abstraction. No CQRS, no unit-of-work until a real multi-repository
transaction needs one, no domain wrapper around every string, no
cache/retry/circuit breaker around every call, and no custom framework where
the standard library already does the job.

See [CONTRIBUTING.md](../CONTRIBUTING.md) for conventions and `AGENTS.md` /
`CLAUDE.md` for the agent operating policy.
