# Design decisions

## Stateless backend

There is no database. Shared runtime state (rate limits, transcript fan-out)
lives in Redis when `EKKO_REDIS__URL` is set. Adding persistence requires a
separate deliberate datastore decision.

## One HTTP contract

REST/OpenAPI covers commands and the read-only prompt catalog (`GET /prompts`).
Template content is opt-in via `include_content=true`. Live transcripts use
SSE (`/transcripts/stream`); platform probes use fixed health endpoints.

## Multi-runtime agent configuration

Skills are byte-identical across `.github`, `.claude`, and `.agents`. Provider
agents and instruction scopes may differ where runtime syntax or the monorepo
requires it. `PROJECT.md` owns project facts; portable skills contain no Ekko
identity tokens.

## Lean active MCP inventory

The MCP manifests define the active inventory. Storybook and Figma remain opt-in
because they require a local service or external authorization.
