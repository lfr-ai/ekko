targetScope = 'subscription'

@description('Project name used for resource naming.')
@minLength(2)
@maxLength(12)
param projectName string = 'ekko'

@description('Deployment environment.')
@allowed([
  'dev'
  'prod'
])
param environment string = 'dev'

@description('Azure region for all resources.')
param location string = 'swedencentral'

@description('Optional resource group name override. Defaults to {project}-{env}-rg.')
param resourceGroupName string = ''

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

var rgName = empty(resourceGroupName) ? '${toLower(projectName)}-${environment}-rg' : resourceGroupName

resource rg 'Microsoft.Resources/resourceGroups@2025-04-01' = {
  name: rgName
  location: location
  tags: {
    project: projectName
    environment: environment
    managedBy: 'bicep'
  }
}

module main 'main.bicep' = {
  name: 'deploy-main-${environment}'
  scope: resourceGroup(rg.name)
  params: {
    location: location
    environment: environment
    resourcePrefix: projectName
    imageTag: imageTag
    imageDigest: imageDigest
    imageName: imageName
    enableApiManagement: enableApiManagement
    publisherEmail: publisherEmail
    requestsPerMinute: requestsPerMinute
    entraTenantId: entraTenantId
    entraAudience: entraAudience
    alertEmail: alertEmail
    langfusePublicKey: langfusePublicKey
    langfuseSecretKey: langfuseSecretKey
    langfuseBaseUrl: langfuseBaseUrl
    promptLabel: promptLabel
    chatModelName: chatModelName
    chatModelVersion: chatModelVersion
    chatModelCapacity: chatModelCapacity
  }
}

@description('Resource group holding every ekko resource.')
output resourceGroupName string = rg.name

@description('Log Analytics workspace resource ID.')
output logAnalyticsWorkspaceId string = main.outputs.logAnalyticsWorkspaceId

@description('Application Insights connection string.')
@secure()
output applicationInsightsConnectionString string = main.outputs.applicationInsightsConnectionString

@description('Container Apps environment resource ID.')
output containerAppsEnvironmentId string = main.outputs.containerAppsEnvironmentId

@description('Container App name.')
output containerAppName string = main.outputs.containerAppName

@description('Container App ingress FQDN.')
output containerAppFqdn string = main.outputs.containerAppFqdn

@description('API Management gateway URL, or empty when disabled.')
output apiManagementGatewayUrl string = main.outputs.apiManagementGatewayUrl

@description('Azure Container Registry login server.')
output acrLoginServer string = main.outputs.acrLoginServer

@description('Key Vault name.')
output keyVaultName string = main.outputs.keyVaultName

@description('Client ID of the app\'s user-assigned managed identity.')
output workloadIdentityClientId string = main.outputs.workloadIdentityClientId

@description('Azure OpenAI endpoint.')
output azureOpenAiEndpoint string = main.outputs.azureOpenAiEndpoint
