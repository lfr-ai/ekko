mock_provider "azapi" {
  mock_data "azapi_client_config" {
    defaults = {
      subscription_id = "00000000-0000-0000-0000-000000000000"
      tenant_id       = "00000000-0000-0000-0000-000000000000"
    }
  }
}

run "dev_defaults" {
  command = plan

  assert {
    condition     = local.resource_group_name == "ekko-dev-rg"
    error_message = "Resource group must follow {project}-{env}-rg."
  }

  assert {
    condition     = length(azapi_resource.api_management) == 0
    error_message = "API Management must be disabled by default."
  }
}

run "prod_with_api_management" {
  command = plan

  variables {
    environment           = "prod"
    enable_api_management = true
    publisher_email       = "ops@example.com"
    entra_tenant_id       = "00000000-0000-0000-0000-000000000000"
    entra_audience        = "api://ekko"
  }

  assert {
    condition     = length(azapi_resource.api_management) == 1
    error_message = "API Management must be created when enabled."
  }
}

run "api_management_requires_publisher_email" {
  command = plan

  variables {
    enable_api_management = true
  }

  expect_failures = [var.publisher_email, var.entra_tenant_id, var.entra_audience]
}
