@description('Azure region.')
param location string

@description('Base name for resources.')
param baseName string

@description('Deployment environment.')
@allowed([
  'dev'
  'prod'
])
param environment string

@description('Tags applied to all resources.')
param tags object

@description('Container App fully qualified domain name (backend URL).')
param backendFqdn string

@description('Email for API Management system notifications.')
@minLength(5)
param publisherEmail string

@description('Requests per minute per caller before rate limiting.')
@minValue(1)
param requestsPerMinute int = 120

@description('Entra tenant ID for gateway token validation.')
@minLength(1)
param entraTenantId string

@description('Application ID URI or client ID for gateway token validation.')
@minLength(1)
param entraAudience string

@description('Log Analytics workspace ARM ID for gateway logs.')
param logAnalyticsWorkspaceId string

var apiManagementName = '${baseName}-apim'
var backendUrl = 'https://${backendFqdn}'
// Both tiers support the rate-limit-by-key policy; Consumption does not.
var skuName = environment == 'prod' ? 'StandardV2' : 'Developer'

var apiPolicyBase = replace(
  loadTextContent('../../policies/api.xml'),
  '{requests-per-minute}',
  string(requestsPerMinute)
)

var tokenValidation = replace(
  replace(loadTextContent('../../policies/validate-token.xml'), '{tenant-id}', entraTenantId),
  '{audience}',
  entraAudience
)

var apiPolicyWithToken = replace(apiPolicyBase, '<!-- validate-token -->', trim(tokenValidation))

resource apiManagement 'Microsoft.ApiManagement/service@2024-05-01' = {
  name: apiManagementName
  location: location
  identity: {
    type: 'SystemAssigned'
  }
  sku: {
    name: skuName
    capacity: 1
  }
  properties: {
    publisherEmail: publisherEmail
    publisherName: apiManagementName
  }
  tags: tags
}

resource api 'Microsoft.ApiManagement/service/apis@2024-05-01' = {
  name: 'backend'
  parent: apiManagement
  properties: {
    displayName: 'Backend'
    apiRevision: '1'
    path: ''
    serviceUrl: backendUrl
    protocols: ['https']
    subscriptionRequired: false
  }
}

resource operations 'Microsoft.ApiManagement/service/apis/operations@2024-05-01' = [
  for method in [
    'GET'
    'HEAD'
    'OPTIONS'
    'POST'
    'PUT'
    'PATCH'
    'DELETE'
  ]: {
    name: toLower(method)
    parent: api
    properties: {
      displayName: method
      method: method
      urlTemplate: '/*'
    }
  }
]

resource apiPolicy 'Microsoft.ApiManagement/service/apis/policies@2024-05-01' = {
  name: 'policy'
  parent: api
  properties: {
    value: apiPolicyWithToken
    format: 'xml'
  }
}

// Newest diagnosticSettings API; no later GA version exists.
#disable-next-line use-recent-api-versions
resource diagnosticSetting 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'gateway-logs'
  scope: apiManagement
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    logs: [
      {
        category: 'GatewayLogs'
        enabled: true
      }
    ]
    metrics: [
      {
        category: 'AllMetrics'
        enabled: true
      }
    ]
  }
}

resource productionLock 'Microsoft.Authorization/locks@2020-05-01' = if (environment == 'prod') {
  scope: apiManagement
  name: 'CanNotDelete'
  properties: {
    level: 'CanNotDelete'
  }
}

@description('API Management instance resource ID.')
output id string = apiManagement.id

@description('Gateway URL for the API Management instance.')
output gatewayUrl string = apiManagement.properties.gatewayUrl

@description('API Management instance principal ID for RBAC.')
output principalId string = apiManagement.identity.principalId
