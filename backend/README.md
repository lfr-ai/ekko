# EKKO backend

Backend package for EKKO (FastAPI + Clean Architecture).

## Runtime state

There is no database or transcript persistence. The current recording is retained
in memory until the next recording or process exit, bounded to 1,000 segments and
128 KiB of UTF-8 text. Exceeding either limit fails finalization rather than
summarizing an incomplete transcript. Run one instance so live transcripts fan
out in-process. Set `APPLICATIONINSIGHTS_CONNECTION_STRING` to export telemetry.

## API surface

- REST is the canonical transport for commands and health:
  - `GET /health` reports process liveness.
  - `POST /stream/start` and `POST /stream/pause` control audio streaming.
  - `GET /stream/status` reports recording state and desktop capture availability.
  - `POST /stream/stop` drains audio and speech callbacks, returning the final
    transcript. Repeated stops return the same completed recording.
  - `POST /summarize` accepts `chunks` and optional `summary_format_template`
    (structure, format, and topic-focus guidance, up to 2,000 characters), returning
    only `summary`.
  - `POST /pii/anonymize` redacts sensitive text.
  - `GET /transcripts/stream` streams live transcript segments over SSE.
- `GET /prompts` lists the active prompt catalog; `?include_content=true` loads
  template content only when requested.
- The retired `/start_stream` and `/pause_stream` paths return `404`.

Recording captures microphone and system audio on the Windows backend host,
not the browser's computer. Missing speech configuration or disabled capture
reports unavailable; it never simulates a successful recording. The UI
automatically summarizes the complete stop response, including late utterances.
Native microphone and loopback PCM is downmixed and continuously resampled
to 16 kHz mono with SoXR; stopping flushes both the resampler and recognition.
Devices stay stopped between recordings.

## Prompts

EKKO reads [bundled templates](src/ekko/ai/prompts/README.md) by default. To use
Langfuse, configure the source and credentials as shown in [`.env.example`](../.env.example).
Langfuse selects each prompt by label (`production` by default) unless a numeric
version is pinned. Inspect the active source from the backend directory:

```bash
uv run --directory src python -m ekko.cli.prompts show
```

Publish the bundled templates as new Langfuse versions, then promote or roll back
by moving the label in Langfuse. Unchanged templates keep their current version.
Publish both updated summary prompts when adopting the summary-format input;
existing Langfuse versions are not overwritten automatically.

```bash
uv run --directory src python -m ekko.cli.prompts push --label development --message "Update summary prompt"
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
