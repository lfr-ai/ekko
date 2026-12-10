# Backend tests

```text
tests/
├── conftest.py      # Shared fixtures (settings, app, clients)
├── unit/            # Fast, isolated tests, incl. import-linter architecture contracts
├── integration/     # In-process API tests with FastAPI test clients
├── e2e/             # API end-to-end flows (browser journeys live in frontend/tests/e2e)
├── property/        # Property-based tests (Hypothesis)
└── performance/     # Benchmarks (pytest-benchmark)
```

## Markers

- `@pytest.mark.unit`: fast, isolated, no I/O
- `@pytest.mark.integration`: in-process API and adapter wiring
- `@pytest.mark.e2e`: real composition with mocked externals
- `@pytest.mark.property`: Hypothesis properties
- `@pytest.mark.performance`: benchmarks
- `@pytest.mark.slow`: tests that take more than a second

## Running tests

```bash
task test                                   # fast gate: backend, agent config, frontend
task test:backend                           # full backend suite (paths relative to backend/)
task test:backend -- tests/integration -m integration
task test:backend -- tests/property
task test:backend -- tests/performance --benchmark-only
task test:backend -- tests/e2e
task test:backend -- tests --cov=src/ekko --cov-report=term-missing
task test:backend -- tests/unit/core/test_types.py
```

## Guidelines

- One behavior per test, named after it (`test_chat_without_azure_key_uses_entra_token_provider`).
- Arrange, act, assert; no inter-test dependencies.
- Mock external services (LLM providers, Azure Speech, Langfuse, Redis); tests
  never make paid model calls.
- Mark every test so selective runs stay accurate.
