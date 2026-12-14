# Architecture

Clean Architecture, enforced by import-linter on the backend and a dependency
checker on the frontend.

```text
cli -> composition -> presentation -> application -> core -> config
                              infrastructure ────────┘
                              ai ────────────────────┘
```

| Layer | Responsibility |
| --- | --- |
| `core/` | Value objects, policies, ports |
| `application/` | Use cases, DTOs |
| `infrastructure/` | External clients (LLM, speech, Langfuse, telemetry) |
| `ai/` | PII anonymization, prompt adapters |
| `presentation/` | FastAPI REST routes |
| `composition/` | DI container, app factory |

## Stack

FastAPI, LiteLLM, Langfuse, and the Azure Monitor OpenTelemetry distro on the backend;
React 19, TypeScript, Vite, Tailwind v4, and shadcn/ui on the
frontend.

## Persistence and observability

There is no database or persistent transcript store; only optional local log
files are written to disk. The current bounded recording buffer lives in memory
until the next recording or process exit. Every response carries an `X-Request-ID` (a valid inbound
value is echoed, anything else is replaced) that is bound to each log line
alongside the OpenTelemetry trace id; `EKKO_LOG_FORMAT=json` emits one JSON
object per line for container log collectors. Metrics go through the
OpenTelemetry API. Setting `APPLICATIONINSIGHTS_CONNECTION_STRING` exports
requests, dependencies, logs, metrics, and exceptions to Application Insights;
the Azure deployment sets it.

EKKO runs as a single instance: one `ekko.exe` on the desktop and
`maxReplicas: 1` on Container Apps. The desktop launcher claims its port with an
exclusive bind before loading the app, so a second or racing launch reuses the
running server. Live
transcripts fan out in-process through `TranscriptBroadcaster`, so no shared
broker is needed. Cloud rate limiting is enforced at the API Management edge
(`azure/iac/policies/api.xml`), not in the app.

## Testing

```text
backend/tests/       # unit (incl. import-linter contracts), integration, property, performance, API e2e
frontend/tests/      # Vitest unit (tests/unit) + mocked Playwright browser journeys (tests/browser)
frontend/e2e/        # Playwright full-stack journeys against the real backend
.agents/guard/tests/ # agent-configuration validators
```

CI uploads backend and frontend coverage to Codecov on every push and pull
request to `main` through OIDC from an upload-only job; no Codecov token is stored.
