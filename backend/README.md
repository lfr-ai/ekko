# Ekko Backend

Backend package for Ekko (FastAPI + Clean Architecture).

## Runtime state

The backend is stateless: it stores no transcripts or summaries. Optional
Redis (`EKKO_REDIS__URL`) shares rate-limit counters and transcript fan-out
across replicas. Set `APPLICATIONINSIGHTS_CONNECTION_STRING` to export
telemetry through the Azure Monitor OpenTelemetry distro.

## API surface

- REST is the canonical transport for commands and health:
  - `GET /health` reports liveness; `GET /ready` checks Redis when configured.
  - `POST /stream/start` and `POST /stream/pause` control audio streaming.
  - `POST /pii/anonymize` redacts sensitive text.
  - `GET /transcripts/stream` streams live transcript segments over SSE.
- `GET /prompts` lists the active prompt catalog; `?include_content=true` loads
  template content only when requested.
- The retired `/start_stream` and `/pause_stream` paths return `404`.

## Prompts

Ekko reads [bundled templates](src/ekko/ai/prompts/README.md) by default. To use
Langfuse, configure the source and credentials as shown in [`.env.example`](../.env.example).
Langfuse selects each prompt by label (`production` by default) unless a numeric
version is pinned. Inspect the active source from the backend directory:

```bash
uv run python -m ekko.cli.prompts show
```

Publish the bundled templates as new Langfuse versions, then promote or roll back
by moving the label in Langfuse. Unchanged templates keep their current version.

```bash
uv run python -m ekko.cli.prompts push --label development --message "Update summary prompt"
```

When upgrading, remove old `EKKO_PROMPTS__VERSION_SET`, `EKKO_PROMPTS__AUTO_PROVISION`
and `EKKO_PROMPTS__DIRECTORY` entries from local env files and deployments. Remove any
old `vN.N` pin; the new version setting only accepts numeric Langfuse versions.
Republish existing templates after migrating `{variable}` placeholders to
Langfuse's `{{variable}}` syntax.

## Testing

Integration and E2E tests run in-process with FastAPI test clients; no server
or database is needed. See [tests/README.md](tests/README.md). From `backend/`:

```bash
uv run pytest tests/e2e -q
```

See the repository root `README.md` for full project documentation.
