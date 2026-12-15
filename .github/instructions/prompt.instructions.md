---
description: Prompt template conventions for bundled and managed prompts
applyTo: "src/**/prompts/**/*.md"
---

# Prompt Template Instructions

Prompt bodies are versioned content files (markdown/plain text), not Python
source — never type-check or f-string-escape them.

## Structure

- One file per logical prompt: `<name>.prompt.md`.
- Markdown headers: role, input contract, validation rules, output format.
- Use `{placeholder}` fields for runtime inputs and escape literal braces.

## Versioning workflow

- Edit bundled templates in `templates/`. Follow the project documentation
  for publishing or promoting managed versions.

## Best Practices

- Explicit, unambiguous output format (exact schema, not "JSON-ish").
- Document the input contract and failure behavior for malformed input.
- Shared fragments (e.g. rules injected into several prompts) live in one
  template referenced by a placeholder marker, never copy-pasted.

## Testing

- Test that a template renders given representative input.
- Run integration/backtests when behavior-affecting content changes.
