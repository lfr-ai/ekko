output "resource_group_name" {
  description = "Resource group holding every ekko resource."
  value       = azapi_resource.resource_group.name
}

output "log_analytics_workspace_id" {
  description = "Log Analytics workspace resource ID."
  value       = azapi_resource.log_analytics.id
}

output "application_insights_connection_string" {
  description = "Application Insights connection string."
  value       = azapi_resource.app_insights.output.properties.ConnectionString
  sensitive   = true
}

output "container_apps_environment_id" {
  description = "Container Apps environment resource ID."
  value       = azapi_resource.container_environment.id
}

output "container_app_name" {
  description = "Container App name."
  value       = azapi_resource.container_app.name
}

output "container_app_fqdn" {
  description = "Container App ingress FQDN."
  value       = azapi_resource.container_app.output.properties.configuration.ingress.fqdn
}

output "api_management_gateway_url" {
  description = "API Management gateway URL, or empty when disabled."
  value       = try(azapi_resource.api_management[0].output.properties.gatewayUrl, "")
}

output "acr_login_server" {
  description = "Azure Container Registry login server."
  value       = local.acr_login_server
}

output "key_vault_name" {
  description = "Key Vault name."
  value       = azapi_resource.key_vault.name
}

output "workload_identity_client_id" {
  description = "Client ID of the app's user-assigned managed identity."
  value       = azapi_resource.workload_identity.output.properties.clientId
}

output "redis_host_name" {
  description = "Azure Managed Redis host name."
  value       = azapi_resource.redis.output.properties.hostName
}

output "azure_openai_endpoint" {
  description = "Azure OpenAI endpoint."
  value       = azapi_resource.openai.output.properties.endpoint
}
