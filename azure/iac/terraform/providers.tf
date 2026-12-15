# azapi only, so every ARM body and API version matches its Bicep twin in
# ../bicep. Authentication is supplied by the environment, never by files:
#   CI:    ARM_USE_OIDC=true, ARM_CLIENT_ID, ARM_TENANT_ID, ARM_SUBSCRIPTION_ID
#   Local: 'az login' and ARM_SUBSCRIPTION_ID
provider "azapi" {}

data "azapi_client_config" "current" {}
