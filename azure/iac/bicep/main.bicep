targetScope = 'resourceGroup'

@description('Primary Azure region for all resources.')
param location string = resourceGroup().location

@description('Deployment environment short name.')
@allowed([
  'dev'
  'prod'
])
param environment string = 'dev'

@description('Prefix used when naming resources.')
@minLength(2)
@maxLength(12)
param resourcePrefix string = 'ekko'

@description('Container image tag to deploy.')
param imageTag string = 'latest'

@description('Optional sha256 image digest; overrides imageTag.')
param imageDigest string = ''

@description('Container image name inside ACR repository.')
param imageName string = 'ekko'

@description('Enable API Management gateway in front of Container App.')
param enableApiManagement bool = false

@description('Email for API Management system notifications (required if enableApiManagement is true).')
param publisherEmail string = ''

@description('Requests per minute per caller for API Management rate limiting.')
param requestsPerMinute int = 120

@description('Entra tenant ID for API Management token validation.')
param entraTenantId string = ''

@description('Entra audience for API Management token validation.')
param entraAudience string = ''

@description('Email for HTTP 5xx alert notifications; leave empty to disable alerting.')
param alertEmail string = ''

@description('Langfuse public key for prompt management; leave empty to disable.')
@secure()
param langfusePublicKey string = ''

@description('Langfuse secret key for prompt management; leave empty to disable.')
@secure()
param langfuseSecretKey string = ''

@description('Langfuse base URL.')
param langfuseBaseUrl string = 'https://cloud.langfuse.com'

@description('Prompt label for Langfuse (e.g. "production", "development").')
param promptLabel string = 'production'

@description('Azure OpenAI chat model; also the deployment name.')
param chatModelName string = 'gpt-4.1-mini'

@description('Azure OpenAI chat model version.')
param chatModelVersion string = '2025-04-14'

@description('Chat deployment capacity in thousands of tokens per minute.')
@minValue(1)
param chatModelCapacity int = 30

var baseName = '${resourcePrefix}-${environment}'
var isProd = environment == 'prod'
var targetPort = 8000
var keyVaultName = take('${baseName}-kv-${uniqueString(resourceGroup().id)}', 24)
var useLangfuse = !empty(langfusePublicKey) && !empty(langfuseSecretKey)
var tags = {
  workload: 'ekko'
  environment: environment
  managedBy: 'bicep'
}

// Created up front so AcrPull and Key Vault roles exist before the app's first revision.
resource workloadIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2024-11-30' = {
  name: '${baseName}-id'
  location: location
  tags: tags
}

module observability 'modules/logAnalytics.bicep' = {
  name: 'deploy-observability'
  params: {
    location: location
    baseName: baseName
    retentionInDays: isProd ? 90 : 30
    tags: tags
  }
}

module registry 'modules/containerRegistry.bicep' = {
  name: 'deploy-acr'
  params: {
    location: location
    baseName: baseName
    tags: tags
    acrSku: isProd ? 'Standard' : 'Basic'
    workloadIdentityName: workloadIdentity.name
  }
}

module keyVault 'modules/keyVault.bicep' = {
  name: 'deploy-key-vault'
  params: {
    location: location
    keyVaultName: keyVaultName
    tags: tags
    enablePurgeProtection: isProd
    workloadIdentityName: workloadIdentity.name
    logAnalyticsWorkspaceId: observability.outputs.workspaceId
    secrets: {
      'langfuse-public-key': langfusePublicKey
      'langfuse-secret-key': langfuseSecretKey
    }
  }
}

module openAi 'modules/openAi.bicep' = {
  name: 'deploy-openai'
  params: {
    location: location
    baseName: baseName
    tags: tags
    modelName: chatModelName
    modelVersion: chatModelVersion
    capacity: chatModelCapacity
    workloadIdentityName: workloadIdentity.name
    logAnalyticsWorkspaceId: observability.outputs.workspaceId
  }
}

module containerEnvironment 'modules/containerEnvironment.bicep' = {
  name: 'deploy-container-environment'
  params: {
    location: location
    baseName: baseName
    logAnalyticsWorkspaceName: '${baseName}-law'
    tags: tags
  }
  dependsOn: [
    observability
  ]
}

var image = empty(imageDigest)
  ? '${registry.outputs.acrLoginServer}/${imageName}:${imageTag}'
  : '${registry.outputs.acrLoginServer}/${imageName}@${imageDigest}'

var settings = union(
  {
    // Host, audio, and file-logging container defaults are baked into the image.
    EKKO_ENVIRONMENT: environment
    EKKO_SERVER__PORT: string(targetPort)
    EKKO_LOG_LEVEL: isProd ? 'WARNING' : 'INFO'
    EKKO_PII_POLICY_PROFILE: isProd ? 'strict' : 'standard'
    EKKO_PROMPTS__SOURCE: useLangfuse ? 'langfuse' : 'filesystem'
    // Keyless Azure OpenAI: DefaultAzureCredential picks the workload identity via AZURE_CLIENT_ID.
    EKKO_CHAT__PROVIDER: 'azure_openai'
    EKKO_CHAT__AZURE_OPENAI_ENDPOINT: openAi.outputs.endpoint
    EKKO_CHAT__DEFAULT_DEPLOYMENT: openAi.outputs.deploymentName
    AZURE_CLIENT_ID: workloadIdentity.properties.clientId
    APPLICATIONINSIGHTS_CONNECTION_STRING: observability.outputs.connectionString
  },
  useLangfuse
    ? {
        EKKO_PROMPTS__LABEL: promptLabel
        EKKO_LANGFUSE__BASE_URL: langfuseBaseUrl
      }
    : {}
)

var keyVaultReferences = useLangfuse
  ? {
      EKKO_LANGFUSE__PUBLIC_KEY: 'langfuse-public-key'
      EKKO_LANGFUSE__SECRET_KEY: 'langfuse-secret-key' // pragma: allowlist secret
    }
  : {}

module containerApp 'modules/containerApp.bicep' = {
  name: 'deploy-container-app'
  params: {
    location: location
    baseName: baseName
    tags: tags
    environmentId: containerEnvironment.outputs.environmentId
    identityId: workloadIdentity.id
    acrLoginServer: registry.outputs.acrLoginServer
    image: image
    keyVaultUri: keyVault.outputs.vaultUri
    settings: settings
    keyVaultReferences: keyVaultReferences
    targetPort: targetPort
    minReplicas: isProd ? 1 : 0
  }
}

module alerts 'modules/alerts.bicep' = if (!empty(alertEmail)) {
  name: 'deploy-alerts'
  params: {
    baseName: baseName
    tags: tags
    alertEmail: alertEmail
    containerAppId: containerApp.outputs.containerAppId
  }
}

module apiManagement 'modules/apiManagement.bicep' = if (enableApiManagement) {
  name: 'deploy-api-management'
  params: {
    location: location
    baseName: baseName
    environment: environment
    tags: tags
    backendFqdn: containerApp.outputs.containerAppFqdn
    publisherEmail: publisherEmail
    requestsPerMinute: requestsPerMinute
    entraTenantId: entraTenantId
    entraAudience: entraAudience
    logAnalyticsWorkspaceId: observability.outputs.workspaceId
  }
}

@description('Log Analytics workspace resource ID.')
output logAnalyticsWorkspaceId string = observability.outputs.workspaceId

@description('Application Insights connection string.')
@secure()
output applicationInsightsConnectionString string = observability.outputs.connectionString

@description('Container Apps environment resource ID.')
output containerAppsEnvironmentId string = containerEnvironment.outputs.environmentId

@description('Container App name.')
output containerAppName string = containerApp.outputs.containerAppName

@description('Container App ingress FQDN.')
output containerAppFqdn string = containerApp.outputs.containerAppFqdn

@description('API Management gateway URL, or empty when disabled.')
output apiManagementGatewayUrl string = apiManagement.?outputs.gatewayUrl ?? ''

@description('Azure Container Registry login server.')
output acrLoginServer string = registry.outputs.acrLoginServer

@description('Key Vault name.')
output keyVaultName string = keyVaultName

@description('Client ID of the app\'s user-assigned managed identity.')
output workloadIdentityClientId string = workloadIdentity.properties.clientId

@description('Azure OpenAI endpoint.')
output azureOpenAiEndpoint string = openAi.outputs.endpoint
