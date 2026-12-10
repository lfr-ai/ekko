ephemeral "azapi_resource_action" "log_analytics_keys" {
  type                   = "Microsoft.OperationalInsights/workspaces@2025-07-01"
  resource_id            = azapi_resource.log_analytics.id
  action                 = "sharedKeys"
  response_export_values = ["primarySharedKey"]
}

resource "azapi_resource" "container_environment" {
  type      = "Microsoft.App/managedEnvironments@2025-07-01"
  parent_id = azapi_resource.resource_group.id
  name      = "${local.base_name}-cae"
  location  = var.location
  tags      = local.tags
  body = {
    properties = {
      workloadProfiles = [{ name = "Consumption", workloadProfileType = "Consumption" }]
      appLogsConfiguration = {
        destination = "log-analytics"
        logAnalyticsConfiguration = {
          customerId = azapi_resource.log_analytics.output.properties.customerId
        }
      }
    }
  }
  sensitive_body = {
    properties = {
      appLogsConfiguration = {
        logAnalyticsConfiguration = {
          sharedKey = ephemeral.azapi_resource_action.log_analytics_keys.output.primarySharedKey
        }
      }
    }
  }
  sensitive_body_version = { "properties.appLogsConfiguration.logAnalyticsConfiguration.sharedKey" = "1" }
}

locals {
  acr_login_server = azapi_resource.registry.output.properties.loginServer
  image = (var.image_digest == ""
    ? "${local.acr_login_server}/${var.image_name}:${var.image_tag}"
  : "${local.acr_login_server}/${var.image_name}@${var.image_digest}")

  settings = merge(
    {
      EKKO_ENVIRONMENT        = var.environment
      EKKO_SERVER__HOST       = "0.0.0.0"
      EKKO_SERVER__PORT       = tostring(local.target_port)
      EKKO_AUDIO__DISABLED    = "true"
      EKKO_LOG_TO_FILE        = "false"
      EKKO_LOG_LEVEL          = local.is_prod ? "WARNING" : "INFO"
      EKKO_PII_POLICY_PROFILE = local.is_prod ? "strict" : "standard"
      EKKO_PROMPTS__SOURCE    = local.use_langfuse ? "langfuse" : "filesystem"
      # Keyless Azure OpenAI: DefaultAzureCredential picks the workload identity via AZURE_CLIENT_ID.
      EKKO_CHAT__PROVIDER                   = "azure_openai"
      EKKO_CHAT__AZURE_OPENAI_ENDPOINT      = azapi_resource.openai.output.properties.endpoint
      EKKO_CHAT__DEFAULT_DEPLOYMENT         = azapi_resource.chat_deployment.name
      AZURE_CLIENT_ID                       = azapi_resource.workload_identity.output.properties.clientId
      APPLICATIONINSIGHTS_CONNECTION_STRING = azapi_resource.app_insights.output.properties.ConnectionString
    },
    local.use_langfuse ? {
      EKKO_PROMPTS__LABEL     = var.prompt_label
      EKKO_LANGFUSE__BASE_URL = var.langfuse_base_url
    } : {},
  )

  # Env var name -> Key Vault secret name.
  key_vault_references = merge(
    { EKKO_REDIS__URL = local.redis_secret_name },
    local.use_langfuse ? {
      EKKO_LANGFUSE__PUBLIC_KEY = "langfuse-public-key"
      EKKO_LANGFUSE__SECRET_KEY = "langfuse-secret-key" # pragma: allowlist secret
    } : {},
  )
}

resource "azapi_resource" "container_app" {
  type      = "Microsoft.App/containerApps@2025-07-01"
  parent_id = azapi_resource.resource_group.id
  name      = "${local.base_name}-ca"
  location  = var.location
  tags      = local.tags

  identity {
    type         = "UserAssigned"
    identity_ids = [azapi_resource.workload_identity.id]
  }

  body = {
    properties = {
      environmentId       = azapi_resource.container_environment.id
      workloadProfileName = "Consumption"
      configuration = {
        activeRevisionsMode = "Single"
        ingress = {
          external      = true
          targetPort    = local.target_port
          allowInsecure = false
          transport     = "auto"
        }
        registries = [{ server = local.acr_login_server, identity = azapi_resource.workload_identity.id }]
        secrets = [for secret in distinct(values(local.key_vault_references)) : {
          name        = secret
          keyVaultUrl = "${azapi_resource.key_vault.output.properties.vaultUri}secrets/${secret}"
          identity    = azapi_resource.workload_identity.id
        }]
      }
      template = {
        containers = [{
          name  = "ekko"
          image = local.image
          env = concat(
            [for name, value in local.settings : { name = name, value = value }],
            [for name, secret in local.key_vault_references : { name = name, secretRef = secret }],
          )
          resources = { cpu = 1.0, memory = "2Gi" }
          probes = [
            { type = "Startup", httpGet = { path = "/health", port = local.target_port }, periodSeconds = 5, failureThreshold = 60 },
            { type = "Liveness", httpGet = { path = "/health", port = local.target_port }, periodSeconds = 30 },
            { type = "Readiness", httpGet = { path = "/ready", port = local.target_port }, periodSeconds = 15 },
          ]
        }]
        scale = {
          minReplicas = local.is_prod ? 1 : 0
          maxReplicas = local.is_prod ? 5 : 3
          rules       = [{ name = "http-concurrency", http = { metadata = { concurrentRequests = "50" } } }]
        }
      }
    }
  }

  response_export_values = ["properties.configuration.ingress.fqdn"]

  # Roles and the Redis secret must exist before the first revision pulls the image and reads secrets.
  depends_on = [azapi_resource.role_assignment, azapi_resource.redis_secret, azapi_resource.langfuse_secret]
}
