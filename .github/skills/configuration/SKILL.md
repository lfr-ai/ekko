---
name: configuration
description: Add or change an environment variable or application configuration value the right way — through a typed settings facet, the env templates, and the from_config protocol. Use when introducing, renaming, or documenting configuration, secrets, or environment variables.
---

# Configuration & environment variables

Configuration is assembled into one `AppConfig` class (backend/src/<package>/config/base.py)
from **nested settings facets** in backend/src/<package>/config/settings/. Each facet
(a `NestedSettings` subclass, which is a `pydantic.BaseModel`) owns one cohesive
group of related fields and composes into `AppConfig` as a typed nested field.
Only `AppConfig` itself subclasses `ConfiguredSettings` (wraps pydantic-settings
`BaseSettings`) with `env_prefix="<PREFIX>_"`, `env_nested_delimiter="__"`, and
`extra="forbid"`. Deployment injects values as environment variables from:
- **Local dev**: `.env` and `.env.local` in the repository root
- **Containers**: directly as container environment variables
- **Cloud (Azure IaC)**: container app environment variables or Key Vault secrets

There are no per-environment configuration classes or `.env.<environment>` files;
per-environment values are injected by the deployment infrastructure at runtime.

## Add or change a variable

1. **Identify or create the facet** that owns the concern (intrinsic app concern
   like `server`, `database`, `prompts` live in `config/settings/*.py`; vendor
   concerns like OAuth, model providers live in `config/settings/integrations/*.py`).
2. **Add a typed field** to the facet using `pydantic.BaseModel` patterns with
   `Field()` for defaults and descriptions. Defaults must be sensible for local
   development; secrets get empty-string defaults (never committed values).
3. **Update `.env.example`** — the single source of truth for all supported
   variables. Only valid keys from your facets; unknown `<PREFIX>_*` keys cause
   startup failure (`extra="forbid"`). Include both required keys and optional
   commented examples.
4. **Never update `.env`** (local dev file); it stays minimal. Developers fill it
   with real values using `.env.example` as the reference.
5. **Type by tier**: a value crossing a trust boundary with an invariant (a bound,
   a format) is a value object; a measured value or knob stays primitive. Secrets
   are `SecretStr`, sourced from env only — never a literal default.
6. **Environment-specific defaults come from deployment**, not from config classes:
   if production needs `log_level=WARNING` while dev needs `log_level=DEBUG`,
   the Azure IaC or container orchestration sets those as env vars.

## Facet naming and structure

Every facet's attribute name on `AppConfig` already carries its concern's context,
so drop field names that repeat it:
- Use `server.port`, not `server.server_port`
- Use `database.path`, not `database.database_path`
- Use `llm.openai_api_key`, not `llm.llm_openai_api_key`

Environment variables then follow the pattern: `<PREFIX>_<FACET>__<FIELD>`:
- `server.port` ← `<PREFIX>_SERVER__PORT`
- `database.path` ← `<PREFIX>_DATABASE__PATH`
- `llm.openai_api_key` ← `<PREFIX>_LLM__OPENAI_API_KEY`

## Top-level cross-cutting fields

Fields directly on `AppConfig` (not nested in a facet) are for truly cross-cutting
concerns:
- `environment: Environment` — which stage (local, dev, staging, prod)
- `debug: bool` — whether to run in debug mode
- `log_level: LogLevel` — minimum log level to emit
- `log_to_file: bool` — whether to write logs to disk (true for dev, false for containers)
- `logs_dir: Path` — directory for log files (default: `<app root>/logs`)
- `log_format: LogFormat` — `text` for humans, `json` for container log collectors
- `pii_policy_profile: str` — PII redaction strictness (standard, strict)

These map to `<PREFIX>_<FIELD>` (no nested delimiter):
- `<PREFIX>_ENVIRONMENT=prod`
- `<PREFIX>_DEBUG=false`
- `<PREFIX>_LOG_LEVEL=WARNING`
- `<PREFIX>_LOG_TO_FILE=false`
- `<PREFIX>_LOGS_DIR=/app/logs`
- `<PREFIX>_LOG_FORMAT=json`
- `<PREFIX>_PII_POLICY_PROFILE=strict`

## Consuming config: `from_config`

A component built from configuration exposes
`from_config(cls, config: _XConfig) -> Self`, where `_XConfig` is a **private**
structural `typing.Protocol` in the same module listing only the fields it reads.
It never imports the aggregate config; the config satisfies `_XConfig`
structurally (PEP 544), keeping the component decoupled from the config layer.
Name the view `_<Component>Config` — never `_<…>Settings`, which is reserved for
the field-owning facets.

Since every facet is nested, `_XConfig` almost always layers **two** Protocols:
an outer one exposing the nested facet as a property returning an inner
Protocol that lists only the leaf fields read from it — mirroring the real
facet's own nesting instead of flattening it away:

```python
class _DatabaseConfig(Protocol):
    @property
    def path(self) -> str: ...


class _RepositoryConfig(Protocol):
    @property
    def database(self) -> _DatabaseConfig: ...
```

A component then reads `config.database.path`, `config.chat_provider.api_key`,
etc. — never a flattened `config.database_path`. See
`infrastructure/persistence/repositories/_base.py` (`_DatabaseConfig` +
`_RepositoryConfig`) and `infrastructure/clients/chat_client.py` (`_ChatProviderConfig`
+ `_ChatConfig`) for the two concrete shapes this takes.

## When `from_config` applies (and when it doesn't)

`from_config` is for a component that reads **external configuration values**
(a connection string, an API key, an endpoint URL, a deployment name) to build
its own state. It is **not** a mandatory interface every port/adapter must
implement — do not add a base class or Protocol method to force it; that would
make every stateless or purely-composed adapter carry a vacuous `from_config`
that ignores its `config` argument, which is worse than not having one. Decide
per adapter:

- **Needs `from_config`**: the adapter's `__init__` params are themselves
  sourced from config (API keys, base URLs, model providers) — e.g. a chat
  client built from Azure OpenAI settings.
- **No config, `__init__` only**: a stateless or in-memory adapter with a
  zero-arg constructor (a pure-function wrapper, an in-memory store). Adding
  `from_config` here would just be `cls()`, discarding its argument — skip it
  and construct the adapter directly in the composition root.
- **Composed from other ports**: an adapter whose dependencies are *other
  already-built ports* (plus maybe one config-derived scalar) is wired
  directly in the composition root from those already-resolved ports, not
  reconstructed from raw config — the container already owns that
  composition; re-deriving it inside `from_config` would duplicate the
  container's wiring logic and hide it from the one place that should own it.

This mirrors the repo's Protocol-first, structural-typing design (PEP 544):
ports are `Protocol`s precisely so nothing is forced through a shared
nominal base class. A short one-line docstring/comment on an adapter that
deliberately has no `from_config` ("stateless, no config needed") is enough
to make the decision self-documenting — no enforcement script should require
every adapter to have one.

### Enforcing it where it does apply: `FromConfigMixin`

For the adapters that DO need `from_config`, forgetting to implement it should
fail loudly, not just fail an on-demand lint script. Mix in
`infrastructure/_from_config.py`'s `FromConfigMixin[ConfigT]` (an `abc.ABC`,
parameterized with the adapter's own private `_XConfig` Protocol) alongside
the adapter's Port:

```python
class ChatClient(ChatClientPort, FromConfigMixin[_ChatConfig]):
    @classmethod
    @override
    def from_config(cls, config: _ChatConfig, /) -> Self: ...
```

This lives entirely in Infrastructure (never Core) precisely because the
`_XConfig` Protocol's fields are often typed with library types (e.g.
`pydantic.SecretStr`) that Core's Hard Rule 18 stdlib-only boundary forbids -
putting the abstract `from_config` requirement on the Core `Protocol` port
itself is not possible without violating that boundary. Since
`FromConfigMixin` is an `abc.ABC`, Python refuses to instantiate a subclass
that omits `from_config` (`TypeError: Can't instantiate abstract class ...`)
- a real runtime guarantee, not a lint suggestion. Do not mix it into a
stateless or ports-composed adapter (see the criteria above) - only where
`from_config` genuinely applies.

Repositories already get an equivalent guarantee a different way: every
concrete repository inherits `RepositoryBase`'s single, shared, non-abstract
`from_config` wholesale (they never redefine it per repository), so there is
no per-repository chance to omit it - no separate mixin needed there.

## Before finishing

- The variable appears in `.env.example` with a default or commented example.
- No secret or machine-specific value is committed.
- Naming holds: `*Settings` owns the fields; `*Config` is the assembled object or a
  structural view of it; `<PREFIX>_<FACET>__<FIELD>` is the env var pattern.
- Every concern — intrinsic or vendor/provider — is a `NestedSettings` field on
  `AppConfig`, never a top-level inherited facet or a per-environment subclass.
- Cross-cutting top-level fields go directly on `AppConfig` (not in a facet) only
  if they affect multiple facets or the core runtime.
- Containers set `<PREFIX>_LOG_TO_FILE=false` so logs go only to stdout/stderr.
- Per-environment defaults (log level, GraphQL IDE, PII profile, etc.) are
  injected by the deployment, not hardcoded in a config class.
- Every `pydantic.BaseModel` or `BaseSettings` subclass sets `extra="forbid"`,
  which means `.env` files with unknown `<PREFIX>_*` keys cause startup failure.

## Templates

- [`assets/nested_settings_facet.py.template`](assets/nested_settings_facet.py.template)
  — one cohesive `NestedSettings` facet (intrinsic or vendor) with defaults and
  optional secrets, composed as a nested field on `AppConfig`.
- [`assets/from_config_component.py.template`](assets/from_config_component.py.template)
  — the private `_XConfig` Protocol + `from_config` classmethod pattern, layered
  to mirror a nested facet.

## Enforcement

- [`scripts/check_from_config_pattern.py`](scripts/check_from_config_pattern.py)
  — flags a `from_config` classmethod whose config parameter is a public type
  (the concrete aggregate config) instead of a private, locally-defined
  `_XConfig` Protocol. Neither ruff nor ty know this project-specific
  convention. Read-only; run:
  `uv run python scripts/check_from_config_pattern.py src/<pkg>`.
