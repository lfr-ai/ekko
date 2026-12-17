# EKKO

[![CI](https://github.com/lfr-ai/ekko/actions/workflows/ci.yml/badge.svg)](https://github.com/lfr-ai/ekko/actions/workflows/ci.yml)
[![CodeQL](https://github.com/lfr-ai/ekko/actions/workflows/codeql-analysis.yml/badge.svg)](https://github.com/lfr-ai/ekko/actions/workflows/codeql-analysis.yml)
[![codecov](https://codecov.io/gh/lfr-ai/ekko/branch/main/graph/badge.svg)](https://codecov.io/gh/lfr-ai/ekko)
[![OpenSSF Scorecard](https://api.securityscorecards.dev/projects/github.com/lfr-ai/ekko/badge)](https://securityscorecards.dev/viewer/?uri=github.com/lfr-ai/ekko)
[![Python 3.14](https://img.shields.io/badge/python-3.14-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**A privacy-first, local voice assistant.** EKKO captures what your computer
hears, transcribes it live, and summarizes it with the chat model of your choice —
after applying regex-based PII redaction to transcript text.

> [!NOTE]
> EKKO is pre-release (0.x) and built for single-user desktop use. It binds to
> `127.0.0.1` and has no multi-user authentication — read
> [SECURITY.md](SECURITY.md) before exposing it to any network.
> Speech and LLM processing can use external providers. Redaction reduces
> exposure but cannot guarantee removal of all personal data.

## Why EKKO?

Meetings, calls, and lectures produce hours of speech that nobody re-listens
to. Cloud meeting bots solve this by sending raw audio and transcripts —
including everyone's personal data — to a third party. EKKO takes the
opposite approach:

- **Local-first.** The app runs on your machine. Outbound calls use your configured
  speech and LLM providers, plus optional prompt-management and telemetry services.
- **Redaction before summarization.** Every transcript chunk passes through
  the PII policy before the LLM gateway. A policy violation fails closed;
  regex coverage is not a guarantee of anonymity.
- **Bring your own model.** [LiteLLM](https://github.com/BerriAI/litellm)
  routes to OpenAI, Azure OpenAI, Anthropic, Gemini, or Cohere, with optional
  fallbacks between deployments.
- **Supply-chain transparent.** The release workflow generates SHA-256 checksums,
  an SPDX SBOM, and build-provenance attestations; no release is published yet.
- **A reference codebase.** Clean Architecture enforced by import-linter on the
  backend and a dependency checker on the frontend, strict typing on both
  sides, and every quality gate runnable locally with one command.

## How it works

```mermaid
flowchart LR
    A[Desktop audio] -->|WASAPI loopback| B[Azure Speech STT]
    B -->|SSE /transcripts/stream| Client[Live transcript in React UI]
    Client -->|Stop and summarize| C[PII anonymizer]
    C -->|redacted text only| D[LiteLLM gateway]
    D --> E[(OpenAI / Azure / Anthropic / ...)]
    D -->|final summary| Client
```

## Features

- Real-time desktop audio capture and speech-to-text (Azure Speech)
- Live transcript streaming over Server-Sent Events
- PII-anonymized LLM summarization with configurable policy profiles
- REST API with OpenAPI docs and a read-only prompt catalog
- Langfuse-managed prompt versions and labels, with bundled templates for offline use
- Request-id correlation, structured text/JSON logs, and optional Azure Monitor
  (Application Insights) traces, logs, and OpenTelemetry metrics
- Cloud-ready: one stateless container image on Azure Container Apps, provisioned
  with your choice of Bicep or Terraform, and keyless Azure OpenAI through
  managed identity
- Single-instance by design: one `ekko.exe` on the desktop, one replica in the cloud

## Quick start

Requires Windows for audio capture, Python 3.14,
[uv](https://docs.astral.sh/uv/), [Bun](https://bun.sh), and
[Task](https://taskfile.dev).

```bash
git clone https://github.com/lfr-ai/ekko.git && cd ekko
task bootstrap
cp .env.example .env    # set EKKO_SPEECH__KEY and EKKO_CHAT__OPENAI_API_KEY
task dev                # API on http://127.0.0.1:8000, UI on http://localhost:3000
```

Open the UI and choose **Start recording**. The default **Summary template**
covers an overview, decisions, action items, and open questions. Edit its headings,
writing style, or focus before recording; **Reset to default** restores it.
Follow the live transcript and choose **Stop and summarize** to finish the
recording and generate a summary. Capture uses the desktop audio of the Windows
machine running EKKO, not the browser microphone. Obtain participants' consent
before recording. Speech processing sends audio to Azure Speech; transcript
redaction happens before summarization, not before speech recognition.

No speech key? Set `EKKO_AUDIO__DISABLED=true` to run the API without audio
capture; recording controls report that capture is unavailable. All settings are documented in
[`.env.example`](.env.example).

When upgrading an existing `.env` or `.env.local`, remove obsolete keys listed
in the [changelog](CHANGELOG.md#removed); unsupported dotenv settings fail startup.
Use `EKKO_LOG_LEVEL=DEBUG` for diagnostic logging and `task dev:backend` for reload,
not application debug/reload flags.

### Windows executable

After `task bootstrap`, run `task build:exe`. It produces one self-contained
file, `backend/dist/ekko.exe`, that bundles the API and the built UI. The launcher
claims its port before loading the app, so launching it again, even during a slow
first start, opens the running instance instead of starting a second server. Task
Manager shows two `ekko.exe` processes per instance: the PyInstaller bootloader
and the server it starts.
Configure providers with the same `EKKO_*` process environment variables;
credentials are not bundled. `EKKO_AUDIO__DISABLED=true` disables recording.
The executable reads no `.env` files and writes logs to `%LOCALAPPDATA%\ekko\logs`.

The build checks executable health, bundled prompts, the UI, and that two
simultaneous launches leave exactly one running server.
Binaries are unsigned; clean-machine validation and a published release are
still required before recommending them for deployment.

## API

Interactive docs are served at `/docs` (Swagger UI) and `/redoc`.

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Liveness probe |
| `POST` | `/summarize` | Anonymize transcript chunks, then summarize them |
| `POST` | `/pii/anonymize` | Redact personal data from text |
| `POST` | `/stream/start`, `/stream/pause` | Control audio capture |
| `GET` | `/stream/status` | Recording state and capture availability |
| `POST` | `/stream/stop` | Drain audio and speech, then return the final transcript |
| `GET` | `/transcripts/stream` | Live transcripts (SSE) |
| `GET` | `/prompts?include_content=false` | Active prompt catalog; opt in to template content |

## Containers and Azure

The same image serves the built UI and API. Run `task docker:up` for a local,
loopback-only Compose stack; the app container is stateless.
[Kiri](https://github.com/libracoder/kiri) can provide the container engine;
Docker Desktop is not required.

Azure Container Apps injects configuration and secret references at runtime;
no production dotenv file or environment-specific Python class is needed.
The Bicep and Terraform deployments both provision Azure OpenAI with keyless
managed-identity auth, Application Insights, and Key Vault, and run exactly one
replica (scale-to-zero in dev).
See [container configuration](docker/README.md) and
[Azure deployment](azure/README.md).
Container audio capture is disabled. Containers serve the UI and summarization
API, but cannot record a remote browser's desktop audio.
Cloud hosting is not a claim of multi-user readiness: keep ingress private or
protect it with authentication.

Prompt publishing and rollback are described in the
[prompt guide](backend/src/ekko/ai/prompts/README.md).

## Development

| Command | What it does |
| --- | --- |
| `task dev` | Run backend and frontend with hot reload |
| `task test` | Fast backend, repository, and frontend tests |
| `task test:all` | Backend unit, integration, property, API E2E, and frontend unit tests |
| `task check` | Fast inner loop: format, lint, architecture, types, fast unit tests |
| `task verify` | Full gate including browser and full-stack journeys and the production build |
| `task ci:backend` | Python-only gate that CI runs through agent-kit's reusable workflow |
| `task lint:api` | Regenerate and lint the OpenAPI contract |
| `task test:browser` | Run mocked Playwright browser journeys (no backend) |
| `task test:e2e` | Run full-stack Playwright journeys against the real backend |
| `task --list` | Every available task |

**Stack:** FastAPI, LiteLLM, Langfuse, Azure Monitor OpenTelemetry, React 19,
TypeScript, Vite, Tailwind CSS v4, and shadcn/ui. See
[docs/architecture.md](docs/architecture.md) for the layer rules.

Browser tests use the Playwright browsers installed by `task bootstrap`.
The tests cover recording, live transcript delivery, final transcription on stop,
summary templates, and provider failures. Full-stack recording tests replace
only the speech and LLM boundaries with deterministic fakes; no paid model calls
or desktop recording occur during tests.
Browser tests start isolated servers: mocked UI on 4173 and full-stack API/UI
pairs on 8001/4175 and 8002/4176, leaving development ports 8000/3000 alone.

Package-specific code and tooling live in [`backend/`](backend/README.md)
and [`frontend/`](frontend/README.md), including their tests and build outputs.
Root files only orchestrate: `Taskfile.yml`, pre-commit, CI, and the shared
agent configuration (validated by `.agents/guard/`).

## Project status

The desktop flow is record, follow the live transcript, then stop and generate a
summary using a format template. Templates do not replace the managed system
prompts. Persistent conversation history and code-signed releases are next — see the
[roadmap](docs/modernization-roadmap.md).

## Contributing

Contributions are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md),
check the [open issues](https://github.com/lfr-ai/ekko/issues), and follow the
[code of conduct](CODE_OF_CONDUCT.md). Questions go through
[SUPPORT.md](SUPPORT.md); vulnerabilities through [SECURITY.md](SECURITY.md).
Decision-making is described in [GOVERNANCE.md](GOVERNANCE.md).

## License

[MIT](LICENSE) © Laurits Fromberg
