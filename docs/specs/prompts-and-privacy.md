# Prompt and privacy requirements

Preserved application requirements. Verify scenario-to-test mappings before
treating these scenarios as implementation evidence.

## Requirement: Prompt resolution uses the configured source

The application MUST resolve prompts from bundled templates or from Langfuse.

### Scenario: Filesystem source resolves bundled prompts

- GIVEN the configured prompt source is `filesystem`
- WHEN `summary_chunks` is requested
- THEN the bundled `summary_chunks` template is loaded without a remote request

### Scenario: Langfuse resolves a pinned version before a label

- GIVEN the configured prompt source is `langfuse` with a numeric version and a label
- WHEN `summary_chunks` is requested
- THEN Langfuse is queried by version and not by label

### Scenario: Startup fails when a prompt cannot be resolved

- GIVEN a configured prompt source that cannot resolve one `Prompt`
- WHEN the application starts
- THEN startup fails with `PromptError` before any request is served

### Scenario: Summarization never falls back to a hard-coded prompt

- GIVEN the prompt source raises `PromptError`
- WHEN a summary is requested
- THEN the error propagates and no model call is made

## Requirement: PII protection before model calls

The system MUST anonymize values matching configured sensitive patterns before outbound LLM calls.

### Scenario: Sensitive content is anonymized in outbound request content

- GIVEN an input containing configured PII patterns
- WHEN the input is processed for model interaction
- THEN matched sensitive values are anonymized
- AND outbound model content does not contain raw matched PII values

### Scenario: Anonymizer failure fails closed under the strict profile

- GIVEN the strict PII profile and an anonymizer that raises
- WHEN text is submitted to `POST /pii/anonymize` or `POST /summarize`
- THEN both endpoints respond 503 with `PII anonymization unavailable`
- AND no model call is made

## Requirement: REST provides a read-only prompt catalog

The API MUST expose the active prompt catalog over REST. Commands also use REST
and live transcripts use Server-Sent Events; no GraphQL transport is required.

### Scenario: Prompt catalog exposes its active source

- GIVEN a client requesting `GET /prompts`
- WHEN the catalog is loaded
- THEN the source selector and prompt keys are returned
- AND template content is not resolved by default

### Scenario: Prompt catalog includes content on request

- GIVEN a client requesting `GET /prompts?include_content=true`
- WHEN the catalog is loaded
- THEN the active source selector and prompt keys are returned
- AND prompt template content is resolved and included
- AND each prompt reports its resolved version (Langfuse number or `local-<sha8>`)
