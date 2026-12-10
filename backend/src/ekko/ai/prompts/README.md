# Prompt Templates

Ekko resolves prompts through one of two sources, chosen by `EKKO_PROMPTS__SOURCE`:

| Source | Use | Version reported |
| --- | --- | --- |
| `filesystem` (default) | Offline, desktop, and tests | `local-<sha256 prefix>` |
| `langfuse` | Managed deployments | Langfuse version number |

## Rules

- Templates live in `templates/` as `{prompt_name}.prompt.md`. The name matches a
  `Prompt` enum value and the Langfuse prompt name.
- Placeholders use Langfuse syntax (`{{content}}`). `ResolvedPrompt.compile` renders
  them exactly like Langfuse's `prompt.compile`, so templates edited in the Langfuse UI
  keep working; unknown placeholders are left untouched.
- Langfuse is the version history. Publish with
  `uv run python -m ekko.cli.prompts push --label production --message "why"`, promote
  by moving a label, and roll back by moving it back or pinning `EKKO_PROMPTS__VERSION`.
- Langfuse fails closed. A fetch error raises `PromptError`; there is no silent
  fallback to the bundled templates or to hard-coded prompt strings.
- Every `Prompt` is resolved once at startup, so a missing or unreachable prompt
  stops the app before it serves traffic and warms the Langfuse cache.
