# Application runtime requirements

Preserved application requirements. Verify scenario-to-test mappings before
treating these scenarios as implementation evidence.

## Requirement: Local development runtime availability

The system MUST expose a local backend runtime and a local frontend runtime for
interactive development.

### Scenario: Backend and frontend are reachable locally

- GIVEN the developer has started the project in development mode
- WHEN the developer opens the configured local backend URL and frontend URL
- THEN both runtimes respond successfully
- AND local development work can proceed without cloud dependencies

## Requirement: Structured logging provides basic observability

The application MUST emit structured access logs for operation timing and
diagnostics, as human-readable text by default or JSON when configured.
No external observability stack is required for local development.

### Scenario: HTTP requests are logged with timing data

- GIVEN the application is running
- WHEN an HTTP request completes
- THEN a structured log entry is emitted with method, route, duration, status,
  and request id
- AND no external services (metrics backend, OTel Collector) are required

## Requirement: Container serves the web application and API together

The application MUST serve the bundled web UI from the same origin as its API
when the container supplies a frontend bundle.

### Scenario: Configured frontend bundle serves the homepage

- GIVEN a container's frontend directory contains an `index.html`
- WHEN a browser requests `GET /`
- THEN the application serves that page without a separate frontend server

## Requirement: Health visibility for backend runtime

The system MUST provide a health endpoint suitable for local service checks.

### Scenario: Health endpoint reports service availability

- GIVEN the backend runtime is started
- WHEN a request is made to the health endpoint
- THEN the endpoint returns a successful status
- AND operators can confirm service availability for local diagnostics

## Requirement: Server-Sent Events transport delivers live transcripts

The system MUST stream live transcript segments to clients over Server-Sent
Events.

### Scenario: Transcript stream endpoint emits transcript events

- GIVEN the backend runtime with an active transcript broadcaster
- WHEN a client connects to the transcript stream endpoint
- THEN transcript segments are delivered as Server-Sent Events
- AND connection lifecycle follows established protocol conventions
