locals {
  apim_name = "${local.base_name}-apim"
  # Shared with the Bicep twin: ../policies holds the single source of truth.
  token_validation = replace(replace(
    file("${path.module}/../policies/validate-token.xml"),
    "{tenant-id}", var.entra_tenant_id),
  "{audience}", var.entra_audience)
  api_policy = replace(
    replace(file("${path.module}/../policies/api.xml"), "{requests-per-minute}", tostring(var.requests_per_minute)),
    "<!-- validate-token -->", trimspace(local.token_validation),
  )
  apim_methods = toset(["GET", "HEAD", "OPTIONS", "POST", "PUT", "PATCH", "DELETE"])
}

resource "azapi_resource" "api_management" {
  count = var.enable_api_management ? 1 : 0

  type      = "Microsoft.ApiManagement/service@2024-05-01"
  parent_id = azapi_resource.resource_group.id
  name      = local.apim_name
  location  = var.location
  tags      = local.tags

  identity {
    type = "SystemAssigned"
  }

  body = {
    # Both tiers support the rate-limit-by-key policy; Consumption does not.
    sku = { name = local.is_prod ? "StandardV2" : "Developer", capacity = 1 }
    properties = {
      publisherEmail = var.publisher_email
      publisherName  = local.apim_name
    }
  }

  response_export_values = ["properties.gatewayUrl"]
}

resource "azapi_resource" "api" {
  count = var.enable_api_management ? 1 : 0

  type      = "Microsoft.ApiManagement/service/apis@2024-05-01"
  parent_id = azapi_resource.api_management[0].id
  name      = "backend"
  body = {
    properties = {
      displayName          = "Backend"
      apiRevision          = "1"
      path                 = ""
      serviceUrl           = "https://${azapi_resource.container_app.output.properties.configuration.ingress.fqdn}"
      protocols            = ["https"]
      subscriptionRequired = false
    }
  }
}

resource "azapi_resource" "api_operation" {
  for_each = var.enable_api_management ? local.apim_methods : toset([])

  type      = "Microsoft.ApiManagement/service/apis/operations@2024-05-01"
  parent_id = azapi_resource.api[0].id
  name      = lower(each.key)
  body = {
    properties = { displayName = each.key, method = each.key, urlTemplate = "/*" }
  }
}

resource "azapi_resource" "api_policy" {
  count = var.enable_api_management ? 1 : 0

  type      = "Microsoft.ApiManagement/service/apis/policies@2024-05-01"
  parent_id = azapi_resource.api[0].id
  name      = "policy"
  body = {
    properties = { value = local.api_policy, format = "xml" }
  }
}

resource "azapi_resource" "gateway_logs" {
  count = var.enable_api_management ? 1 : 0

  type      = "Microsoft.Insights/diagnosticSettings@2021-05-01-preview"
  parent_id = azapi_resource.api_management[0].id
  name      = "gateway-logs"
  body = {
    properties = {
      workspaceId = azapi_resource.log_analytics.id
      logs        = [{ category = "GatewayLogs", enabled = true }]
      metrics     = [{ category = "AllMetrics", enabled = true }]
    }
  }
}

resource "azapi_resource" "api_management_lock" {
  count = var.enable_api_management && local.is_prod ? 1 : 0

  type      = "Microsoft.Authorization/locks@2020-05-01"
  parent_id = azapi_resource.api_management[0].id
  name      = "CanNotDelete"
  body = {
    properties = { level = "CanNotDelete" }
  }
}
