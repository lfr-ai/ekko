# Security policy

## Reporting a vulnerability

Do not open a public issue, discussion, or pull request for a vulnerability.
Use **Security → Report a vulnerability** on
[lfr-ai/ekko](https://github.com/lfr-ai/ekko/security). If that form is
unavailable, email [lfr@tik-ai.dk](mailto:lfr@tik-ai.dk).

Include the affected commit or release, a minimal reproduction with synthetic
data, and the impact. Never attach real transcripts, audio, API keys, or
personal data. EKKO is maintained on a best-effort basis: there is no response
SLA or bug bounty, but reports are acknowledged and fixed privately before
public disclosure.

## Supported versions

EKKO is pre-release (0.x). Only the latest commit on `main` and the newest
release, if one exists, receive security fixes.

## Deployment boundaries

- EKKO defaults to local desktop use. The API binds to `127.0.0.1` by default and
  auto-authenticates every request as a local user; it has no multi-user
  authentication. Do not expose it to a network without adding your own
  authentication and TLS in front of it.
- Containers bind to `0.0.0.0` for ingress, not as an authorization boundary.
  Keep Azure ingress private or enforce identity at the gateway, prevent direct
  backend bypass, and configure trusted proxies only in that deployment.
- Text is PII-anonymized with regex rules before it reaches an LLM.
  This reduces exposure but does not guarantee that all personal data is
  removed; review the configured provider's data-handling terms.
- Provide secrets through environment variables (see `.env.example`), your
  platform's secret store, or a secret manager. Never commit secrets;
  `detect-secrets` runs on every commit.

## Supply chain

- Dependencies are exact-pinned and installed only from hashed lockfiles
  (`uv sync --locked`, `bun install --frozen-lockfile`). Bun never runs
  install scripts and skips releases younger than three days.
- GitHub Actions and pre-commit hooks are pinned by commit SHA, and container
  base images by digest.
- Dependabot updates every pinned ecosystem (uv, Bun, Actions, pre-commit
  hooks, images, dev container features, and Terraform providers) after a
  14-day cooldown; security updates skip the cooldown. CI runs `pip-audit` and
  `bun audit`, and the required `Dependency changes` check
  (`actions/dependency-review-action`) blocks PRs that add vulnerable packages.
  Only Dependabot-authored, non-major updates that pass CI are auto-approved
  and merged.
- Workflows default to `permissions: {}` or read-only `contents`, grant write
  scopes per job, and never persist checkout credentials.
