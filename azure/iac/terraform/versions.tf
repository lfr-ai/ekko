# Commit .terraform.lock.hcl so every run installs the same provider builds;
# refresh it deliberately with 'terraform init -upgrade' and
# 'terraform providers lock -platform=...'.
terraform {
  # Write-only sensitive_body and ephemeral resources need 1.11 or later.
  required_version = ">= 1.11.0, < 2.0.0"

  required_providers {
    azapi = {
      source  = "Azure/azapi"
      version = "~> 2.14"
    }
  }

  # Partial configuration: values come from environments/<env>/backend.hcl
  # at 'terraform init -backend-config=...' time, so no environment is
  # hard-coded here. Azure Blob storage locks state with a blob lease.
  backend "azurerm" {}
}
