resource "azapi_resource" "resource_group" {
  type      = "Microsoft.Resources/resourceGroups@2024-03-01"
  parent_id = local.subscription_id
  name      = local.resource_group_name
  location  = var.location
  tags      = { project = var.project_name, environment = var.environment, managedBy = "terraform" }
  body      = {}
}

# Created up front so AcrPull and Key Vault roles exist before the app's first revision.
resource "azapi_resource" "workload_identity" {
  type      = "Microsoft.ManagedIdentity/userAssignedIdentities@2024-11-30"
  parent_id = azapi_resource.resource_group.id
  name      = "${local.base_name}-id"
  location  = var.location
  tags      = local.tags
  body      = {}

  response_export_values = ["properties.principalId", "properties.clientId"]
}

# --- Observability ---------------------------------------------------------

resource "azapi_resource" "log_analytics" {
  type      = "Microsoft.OperationalInsights/workspaces@2025-07-01"
  parent_id = azapi_resource.resource_group.id
  name      = "${local.base_name}-law"
  location  = var.location
  tags      = local.tags
  body = {
    properties = {
      sku             = { name = "PerGB2018" }
      retentionInDays = local.is_prod ? 90 : 30
    }
  }

  response_export_values = ["properties.customerId"]
}

resource "azapi_resource" "app_insights" {
  type      = "Microsoft.Insights/components@2020-02-02"
  parent_id = azapi_resource.resource_group.id
  name      = "${local.base_name}-appi"
  location  = var.location
  tags      = local.tags
  body = {
    kind = "web"
    properties = {
      Application_Type    = "web"
      WorkspaceResourceId = azapi_resource.log_analytics.id
      IngestionMode       = "LogAnalytics"
    }
  }

  response_export_values = ["properties.ConnectionString"]
}

# --- Container registry ----------------------------------------------------

resource "azapi_resource" "registry" {
  type      = "Microsoft.ContainerRegistry/registries@2025-11-01"
  parent_id = azapi_resource.resource_group.id
  name      = local.acr_name
  location  = var.location
  tags      = local.tags
  body = {
    sku = { name = local.is_prod ? "Standard" : "Basic" }
    properties = {
      adminUserEnabled     = false
      anonymousPullEnabled = false
      publicNetworkAccess  = "Enabled"
    }
  }

  response_export_values = ["properties.loginServer"]
}

# --- Key Vault -------------------------------------------------------------

resource "azapi_resource" "key_vault" {
  type      = "Microsoft.KeyVault/vaults@2025-05-01"
  parent_id = azapi_resource.resource_group.id
  name      = local.key_vault_name
  location  = var.location
  tags      = local.tags
  body = {
    properties = {
      tenantId                  = data.azapi_client_config.current.tenant_id
      sku                       = { family = "A", name = "standard" }
      enableRbacAuthorization   = true
      enableSoftDelete          = true
      softDeleteRetentionInDays = 90
      # Irreversible once set, so reserved for production.
      enablePurgeProtection = local.is_prod ? true : null
      publicNetworkAccess   = "Enabled"
    }
  }

  response_export_values = ["properties.vaultUri"]
}

resource "azapi_resource" "langfuse_secret" {
  for_each = local.use_langfuse ? toset(["langfuse-public-key", "langfuse-secret-key"]) : toset([])

  type      = "Microsoft.KeyVault/vaults/secrets@2025-05-01"
  parent_id = azapi_resource.key_vault.id
  name      = each.key
  body      = {}
  # Write-only: the value never lands in state or plan files.
  sensitive_body = {
    properties = { value = each.key == "langfuse-public-key" ? var.langfuse_public_key : var.langfuse_secret_key }
  }
  sensitive_body_version = { "properties.value" = "1" }
}

# --- Azure OpenAI ----------------------------------------------------------

resource "azapi_resource" "openai" {
  type      = "Microsoft.CognitiveServices/accounts@2025-06-01"
  parent_id = azapi_resource.resource_group.id
  name      = local.openai_name
  location  = var.location
  tags      = local.tags
  body = {
    kind = "OpenAI"
    sku  = { name = "S0" }
    properties = {
      customSubDomainName = local.openai_name
      # Keyless: callers authenticate with Entra ID tokens only.
      disableLocalAuth    = true
      publicNetworkAccess = "Enabled"
    }
  }

  response_export_values = ["properties.endpoint"]
}

resource "azapi_resource" "chat_deployment" {
  type      = "Microsoft.CognitiveServices/accounts/deployments@2025-06-01"
  parent_id = azapi_resource.openai.id
  name      = var.chat_model_name
  body = {
    sku = { name = "GlobalStandard", capacity = var.chat_model_capacity }
    properties = {
      model                = { format = "OpenAI", name = var.chat_model_name, version = var.chat_model_version }
      versionUpgradeOption = "OnceCurrentVersionExpired"
    }
  }
}

# --- Role assignments ------------------------------------------------------

resource "azapi_resource" "role_assignment" {
  for_each = {
    acr_pull          = azapi_resource.registry.id
    key_vault_secrets = azapi_resource.key_vault.id
    openai_user       = azapi_resource.openai.id
  }

  type      = "Microsoft.Authorization/roleAssignments@2022-04-01"
  parent_id = each.value
  # Deterministic GUID so re-applies are idempotent.
  name = uuidv5("url", "${each.value}/${azapi_resource.workload_identity.id}/${local.role_ids[each.key]}")
  body = {
    properties = {
      roleDefinitionId = "${local.subscription_id}/providers/Microsoft.Authorization/roleDefinitions/${local.role_ids[each.key]}"
      principalId      = azapi_resource.workload_identity.output.properties.principalId
      principalType    = "ServicePrincipal"
    }
  }
}

# --- Audit logs ------------------------------------------------------------

# Newest diagnosticSettings API supporting categoryGroup.
resource "azapi_resource" "audit_logs" {
  for_each = {
    key_vault = { id = azapi_resource.key_vault.id, metrics = [] }
    openai    = { id = azapi_resource.openai.id, metrics = [{ category = "AllMetrics", enabled = true }] }
  }

  type      = "Microsoft.Insights/diagnosticSettings@2021-05-01-preview"
  parent_id = each.value.id
  name      = "audit-logs"
  body = {
    properties = {
      workspaceId = azapi_resource.log_analytics.id
      logs        = [{ categoryGroup = "audit", enabled = true }]
      metrics     = each.value.metrics
    }
  }
}

# --- Azure Managed Redis ---------------------------------------------------

# Shared store for rate limiting and cross-replica transcript fan-out;
# required for correctness once the container app scales beyond one replica.
resource "azapi_resource" "redis" {
  type      = "Microsoft.Cache/redisEnterprise@2025-07-01"
  parent_id = azapi_resource.resource_group.id
  name      = "${local.base_name}-amr"
  location  = var.location
  tags      = local.tags
  body = {
    sku = { name = "Balanced_B0" }
    properties = {
      highAvailability    = local.is_prod ? "Enabled" : "Disabled"
      minimumTlsVersion   = "1.2"
      publicNetworkAccess = "Enabled"
    }
  }

  response_export_values = ["properties.hostName"]
}

# EnterpriseCluster exposes a single proxy endpoint, so the app's
# non-cluster redis-py client and pub/sub fan-out work unchanged.
resource "azapi_resource" "redis_database" {
  type      = "Microsoft.Cache/redisEnterprise/databases@2025-07-01"
  parent_id = azapi_resource.redis.id
  name      = "default"
  body = {
    properties = {
      clientProtocol           = "Encrypted"
      port                     = 10000
      clusteringPolicy         = "EnterpriseCluster"
      evictionPolicy           = "VolatileLRU"
      accessKeysAuthentication = "Enabled"
    }
  }

  response_export_values = ["properties.port"]
}

ephemeral "azapi_resource_action" "redis_keys" {
  type                   = "Microsoft.Cache/redisEnterprise/databases@2025-07-01"
  resource_id            = azapi_resource.redis_database.id
  action                 = "listKeys"
  response_export_values = ["primaryKey"]
}

resource "azapi_resource" "redis_secret" {
  type      = "Microsoft.KeyVault/vaults/secrets@2025-05-01"
  parent_id = azapi_resource.key_vault.id
  name      = local.redis_secret_name
  body      = {}
  sensitive_body = {
    properties = {
      value = "rediss://:${ephemeral.azapi_resource_action.redis_keys.output.primaryKey}@${azapi_resource.redis.output.properties.hostName}:${azapi_resource.redis_database.output.properties.port}/0"
    }
  }
  # Bump to rotate the stored connection string after regenerating Redis keys.
  sensitive_body_version = { "properties.value" = "1" }
}
