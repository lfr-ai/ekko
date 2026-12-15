---
description: CI/CD conventions for GitHub Actions workflows — SHA pinning, least privilege, OIDC deploys, build-once/deploy-by-digest, reuse, and keeping CI gates aligned with the local task runner.
applyTo: ".github/workflows/*.yml, .github/workflows/*.yaml"
---

# CI/CD pipeline conventions

GitHub Actions under `.github/workflows/` is this repo's only CI/CD system; do
not add an Azure Pipelines (`.azuredevops/`) mirror. Keep workflow YAML
minimal, pinned, and aligned with the local task gates.

## Alignment with local gates

- A pipeline runs the same checks the local loop runs — do not invent a CI-only
  lint/test path. Mirror the declared task-runner targets (tests, lint/format,
  type-check, pre-commit) so a green local run means a green CI run.
- When you add or rename a local check (a task-runner target or a pre-commit
  hook), update the pipeline that runs it in the same change-set.

## Safety

- Never inline a secret, token, PAT, or connection string. Use GitHub
  secrets/variables and reference them by name; Azure access uses OIDC with
  no stored Azure credentials.
- Grant least privilege: a top-level `permissions: contents: read`, with write
  scopes (`id-token`, `attestations`, ...) only on the jobs that need them.
- Pin every action to a full commit SHA with a `# vX.Y.Z` comment and every
  tool to an exact version, never a floating `latest`.
- Restrict what runs for external contributions; never expose secrets to
  fork-triggered runs.

## Delivery

- Build once, deploy by digest: a job without an `environment` builds, pushes,
  and attests the image; deploy jobs `needs` it, deploy `image@sha256:...`,
  never rebuild, and never cancel in progress. Every job has `timeout-minutes`.

## Structure

- Factor repeated steps into a composite action or reusable workflow instead
  of copy-pasting across jobs.
- Keep tunable values (versions, thresholds, cache dirs) in one shared variables
  file, not scattered inline.
- Cache dependency downloads keyed by lockfile hash; keep independent jobs
  parallel and let each fail fast with an obvious failing gate.

## Before finishing

- Validate the YAML (actionlint and the workflow schema run in pre-commit) and
  re-check that every gate a reviewer relies on still runs. Update the
  relevant README when you change the gate set.
