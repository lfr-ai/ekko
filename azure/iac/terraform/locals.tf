locals {
  base_name           = "${var.project_name}-${var.environment}"
  is_prod             = var.environment == "prod"
  target_port         = 8000
  subscription_id     = "/subscriptions/${data.azapi_client_config.current.subscription_id}"
  resource_group_name = var.resource_group_name != "" ? var.resource_group_name : "${lower(var.project_name)}-${var.environment}-rg"
  # Built from known inputs (not the resource output) so derived names are known at plan time.
  resource_group_id = "${local.subscription_id}/resourceGroups/${local.resource_group_name}"
  unique_suffix     = provider::azapi::unique_string([local.resource_group_id])

  key_vault_name    = substr("${local.base_name}-kv-${local.unique_suffix}", 0, 24)
  openai_name       = "${local.base_name}-oai-${local.unique_suffix}"
  acr_name          = lower(replace("${local.base_name}acr", "-", ""))
  redis_secret_name = "redis-connection-string" # pragma: allowlist secret
  # nonsensitive: only the on/off decision is exposed, never the key values.
  use_langfuse = nonsensitive(var.langfuse_public_key != "" && var.langfuse_secret_key != "")

  tags = {
    workload    = "ekko"
    environment = var.environment
    managedBy   = "terraform"
  }

  # Built-in role definition IDs (identical in every tenant).
  role_ids = {
    acr_pull          = "7f951dda-4ed3-4680-a7ca-43fe172d538d"
    key_vault_secrets = "4633458b-17de-408a-b874-0445c86b69e6"
    openai_user       = "5e0bd9bd-7b93-4f28-af87-19fc36ad61bd"
  }
}
