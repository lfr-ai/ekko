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
| `infrastructure/` | External clients (LLM, speech, Langfuse, Redis) |
| `ai/` | PII anonymization, prompt adapters |
| `presentation/` | FastAPI REST routes |
| `composition/` | DI container, app factory |

## Stack

FastAPI, LiteLLM, Langfuse, and the Azure Monitor OpenTelemetry distro on the backend;
React 19, TypeScript, Vite, Tailwind v4, shadcn/ui, and TanStack Query on the
frontend.

## Persistence and observability

The backend is stateless: no database, nothing written to disk except optional
local log files. Every response carries an `X-Request-ID` (a valid inbound
value is echoed, anything else is replaced) that is bound to each log line
alongside the OpenTelemetry trace id; `EKKO_LOG_FORMAT=json` emits one JSON
object per line for container log collectors. Metrics go through the
OpenTelemetry API. Setting `APPLICATIONINSIGHTS_CONNECTION_STRING` exports
requests, dependencies, logs, metrics, and exceptions to Application Insights;
the Azure deployment sets it.

Rate limiting and live-transcript fan-out keep their state in-process by
default, which is only correct with one replica. Set `EKKO_REDIS__URL` to share
that state across replicas (`slowapi` counters plus a Redis Pub/Sub relay in
`composition/lifespan.py`); Container Apps scales past one replica in
production, so production deployments should always set it.

## Testing

```text
backend/tests/       # unit (incl. import-linter contracts), integration, property, performance, API e2e
frontend/tests/      # Vitest unit + Playwright full-stack e2e
.agents/guard/tests/ # agent-configuration validators
```

CI uploads backend and frontend coverage to Codecov on every push and pull
request to `master` (requires the `CODECOV_TOKEN` repository secret).
