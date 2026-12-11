# Azure deployment

Ekko ships the same infrastructure twice, in Bicep (`iac/bicep/`) and in
Terraform (`iac/terraform/`, `azapi` provider, same API versions). Use one
tool per environment; both provision:

- Azure Container Apps (Consumption workload profile) running the image.
- Azure Container Registry holding the image.
- Azure OpenAI with one chat model deployment (`gpt-4.1-mini` by default).
  Local (key) auth is disabled; the app authenticates with its managed identity.
- Azure Key Vault holding every runtime secret (RBAC, soft delete, purge
  protection in production, audit logs to Log Analytics).
- A user-assigned managed identity with `AcrPull`, `Key Vault Secrets User`,
  and `Cognitive Services OpenAI User`, granted before the app's first
  revision, so there is no first-deploy race.
- Log Analytics and workspace-based Application Insights; the app exports
  requests, dependencies, logs, and exceptions through the Azure Monitor
  OpenTelemetry distro. The Container Apps environment sends console and
  system logs to the workspace through an Azure Monitor diagnostic setting,
  so no workspace shared key is read or stored.
- An optional API Management gateway, enabled in production.
- Optional alerting: when `ALERT_EMAIL` (`alert_email` in Terraform) is set,
  an action group emails that address if the app returns more than five HTTP
  5xx responses in five minutes.

GitHub remains the public source repository and GitHub Actions is the only
CI/CD system; there is no Azure Pipelines mirror. The deployment workflow
builds the same image as local Compose; Azure Container Apps serves the web UI
and API from one HTTPS origin. Windows audio capture remains desktop-only.
Its `build` job pushes and attests the image once; the `deploy` job `needs`
it and rolls forward to that SHA-256 digest, never a mutable tag or a rebuild.
Pick the tool with the workflow's `iac` input (pushes use Bicep). Direct
deployments can pass `imageDigest` (Bicep) or `image_digest` (Terraform).

Do not expose an unauthenticated instance to users or send real transcripts
to it. Configure access control before opening ingress. The app is stateless
and runs as a single replica (`maxReplicas: 1`, scale to zero outside
production): live transcripts fan out in-process, so there is no shared broker
to scale out. See Microsoft Learn
on [Container Apps authentication](https://learn.microsoft.com/azure/container-apps/authentication).

Data-plane resources use public endpoints protected by TLS and Entra ID RBAC;
only optional Langfuse keys live in Key Vault. The next hardening step is a VNet-integrated Container
Apps environment with private endpoints for ACR (Premium), Key Vault, and Azure
OpenAI, plus a VNet-connected runner to push images. Static IaC
validation alone is not evidence that networking works.

## Entry points

Bicep (`iac/bicep/`):

- `deploy.bicep` — subscription-scoped entry point; creates the resource
  group and deploys the workload.
- `main.bicep` — resource-group-scoped workload modules.
- `parameters/base.bicepparam` — shared values; the `dev/` and `prod/`
  parameter files `extends` it and override only what differs.
- `modules/` — individual Azure resource modules.
- `bicepconfig.json` — linter rules (errors fail CI) and LF formatting.

Terraform (`iac/terraform/`):

- `*.tf` — one root module mirroring `deploy.bicep`, grouped by concern.
- `environments/<env>/terraform.tfvars` — per-environment values; secrets come
  from `TF_VAR_*` variables.
- `environments/<env>/backend.hcl` — remote state in Azure Storage with Entra
  ID auth. Create that storage account once before the first `init`.
- `tests/` — `terraform test` plan assertions with a mocked provider.

Both tools share the API Management policies in `iac/policies/`.
The deploying principal needs `Contributor` plus permission to create role
assignments (`Role Based Access Control Administrator` or
`User Access Administrator`) on the subscription or resource group.

The deployment entry point currently accepts `dev` and `prod`. Review the
environment parameters and resulting deployment preview before provisioning.

## Validate and preview

The `Bicep validation` workflow lints and builds the template and both
parameter files and checks formatting. Run the same checks locally from
`azure/iac/bicep`:

```powershell
bicep lint deploy.bicep
bicep build deploy.bicep
bicep build-params parameters/dev/deploy.dev.bicepparam
bicep format main.bicep
```

Preview a development deployment before applying it:

```powershell
az deployment sub what-if `
  --location swedencentral `
  --template-file azure/iac/bicep/deploy.bicep `
  --parameters azure/iac/bicep/parameters/dev/deploy.dev.bicepparam
```

The `Terraform validation` workflow runs `fmt`, `validate`, `test`, and
TFLint. Locally, from `azure/iac/terraform`:

```powershell
terraform fmt -check -recursive
terraform init -backend=false
terraform validate
terraform test
terraform init -backend-config=environments/dev/backend.hcl -reconfigure
terraform plan -var-file=environments/dev/terraform.tfvars
```

Use the corresponding production parameter file only after reviewing the
environment-specific resource settings and cost/security impact. Deployment is
an operator action; see `azure/iac/` for the source of truth.

## Runtime configuration

The image is environment-neutral and bakes in the container defaults:
`EKKO_SERVER__HOST=0.0.0.0`, port `8000`, disabled desktop audio, and stdout-only
logging. The IaC adds the environment, log level, PII profile, chat settings,
and `APPLICATIONINSIGHTS_CONNECTION_STRING`. Startup and liveness
probes use `/health`; the readiness probe uses the hidden `/readiness` alias
of the same handler.

Chat is keyless: the IaC sets `EKKO_CHAT__PROVIDER=azure_openai`, the endpoint,
the deployment name, and `AZURE_CLIENT_ID` (the workload identity), and the app
requests Entra ID tokens through `DefaultAzureCredential`. Choose the model with
`EKKO_CHAT__DEFAULT_DEPLOYMENT` and `AZURE_OPENAI_MODEL_VERSION` in the
deployment process; check
[region availability](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure-region-availability)
and the [retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule)
first. When Langfuse keys are supplied, the deployment writes them to Key Vault; the
Container App references them through its managed identity, so values never
appear in the app definition or the image. Optional Langfuse management needs both
`EKKO_LANGFUSE__PUBLIC_KEY` and `EKKO_LANGFUSE__SECRET_KEY`; omit both for bundled
prompts.

The GitHub deployment workflow reads these same names from the selected
`dev`/`prod` environment: both Langfuse keys are **secrets**; model and base URL
values and the optional `ALERT_EMAIL` are **variables**. Both
jobs log in with OIDC through `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, and
`AZURE_SUBSCRIPTION_ID` secrets, with no stored Azure credentials. The `build`
job binds no environment, so it reads **repository** secrets for an identity
that only holds `AcrPush`, with a federated credential for
`repo:<owner>/<repo>:ref:refs/heads/master`. The `deploy` job reads the
**environment** secrets for an identity that may deploy, federated on
`repo:<owner>/<repo>:environment:<dev|prod>`. Protect `prod` with required
reviewers.

## Optional API gateway

Development disables API Management. Production requires
`APIM_PUBLISHER_EMAIL`, `ENTRA_TENANT_ID`, and `ENTRA_AUDIENCE` in the deployment
environment; there are no fake identity defaults. The gateway validates Entra
tokens, rate-limits callers, streams responses without buffering, and sends
gateway diagnostics to Log Analytics. Developer (non-production) and
Standard v2 (production) tiers support the configured `rate-limit-by-key`
policy; both incur charges.

Gateway authentication does **not** close the Container App's direct public
ingress. Restrict backend access and integrate browser authentication before
exposing user data. The gateway is not a substitute for application-level
authorization or tenant isolation.
