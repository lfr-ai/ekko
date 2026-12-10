# LLM integration requirements

Preserved application requirements. Verify scenario-to-test mappings before
treating these scenarios as implementation evidence.

## Requirement: LLM integration uses a unified provider-agnostic adapter

The LLM chat layer MUST use a unified provider-agnostic SDK that supports
multiple providers through a single interface, following Clean Architecture
port/adapter boundaries.

### Scenario: Chat adapter implements ChatPort using LiteLLM

- GIVEN the infrastructure LLM adapter
- WHEN the adapter is reviewed
- THEN it implements the `ChatPort` protocol defined in `core/ports/`
- AND it uses LiteLLM `completion()` / `acompletion()` for provider-agnostic calls
- AND provider routing is determined by model name prefix convention
- AND the core domain has no dependency on LiteLLM or any LLM SDK

### Scenario: LLM adapter supports both sync and async invocation

- GIVEN a configured LLM adapter
- WHEN both sync and async chat methods are called
- THEN both return well-formed response text
- AND error handling maps provider errors to domain-appropriate exceptions

### Scenario: LLM adapter supports retry and fallback across deployments

- GIVEN multiple LLM deployments are configured
- WHEN the primary deployment fails or is rate-limited
- THEN the adapter falls back to an alternative deployment
- AND retry behavior is configurable through settings

### Scenario: LLM observability callbacks are configurable

- GIVEN observability integration settings
- WHEN LLM calls are made
- THEN success and failure callbacks can emit telemetry to configured sinks
- AND cost-per-request tracking is available when enabled
