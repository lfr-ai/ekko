---
description: Infrastructure and operations config conventions for IaC (Bicep/Terraform), reverse proxies (Caddy/nginx), and observability (OpenTelemetry/Azure Monitor) — parameterized per-environment deploys, pinned versions, least-privilege identity, no secrets, and validate-before-apply.
applyTo: "**/*.bicep, **/*.bicepparam, **/*.tf, **/*.tfvars, **/Caddyfile, **/*.caddy"
---

# Infrastructure and operations config conventions

Validate the layers that exist; do not add an alternate IaC or orchestration
stack for completeness. The `infrastructure-validation` skill owns the
full workflow; the rules below always apply when editing IaC,
reverse-proxy, or observability config. Read the deploy targets from `PROJECT.md`.

## Infrastructure as code (Bicep/Terraform)

- Parameterize per-environment differences: the same template deploys every
  environment, differing only by a parameter/variable file — never fork logic
  per environment in code.
- Pin module and provider versions; require a remote, locked state backend for
  Terraform and never commit state.
- Mark sensitive parameters/outputs (`@secure()` / `sensitive = true`); use a
  managed identity and least-privilege RBAC, never embedded credentials.
- Treat a `what-if`/plan as a review artifact — stop on any unexplained
  destructive replacement, public exposure, or broad RBAC. Agents never apply; a
  human or a separate deploy identity does.

## Reverse proxy (Caddy/nginx)

- Terminate TLS at the proxy, set security headers, bound upstream timeouts, and
  define the trusted-proxy boundary. Keep hosts and secrets in env/import files,
  not inline.

## Observability (OpenTelemetry/Azure Monitor)

- Emit telemetry through the OpenTelemetry API and export it with the Azure
  Monitor distro; never add a scrape endpoint or a self-hosted metrics stack.
- Keep metric names and attributes stable and low-cardinality, following the
  OpenTelemetry semantic conventions; alerts and workbooks must query telemetry
  the app actually emits.
- Provision alerts and workbooks as IaC, not hand-edited in the portal.

## Before finishing

- Run the layer's static validation (Bicep build, `terraform validate`, or a
  config render) before any credentialed step, and update the owning operational
  doc and env templates when operator-visible behavior changes.
