@description('Azure region.')
param location string

@description('Base name for resources.')
param baseName string

@description('Log Analytics workspace name in this resource group.')
param logAnalyticsWorkspaceName string

@description('Tags applied to all resources.')
param tags object

resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2025-07-01' existing = {
  name: logAnalyticsWorkspaceName
}

resource containerEnvironment 'Microsoft.App/managedEnvironments@2025-07-01' = {
  name: '${baseName}-cae'
  location: location
  tags: tags
  properties: {
    workloadProfiles: [
      {
        name: 'Consumption'
        workloadProfileType: 'Consumption'
      }
    ]
    // Azure Monitor routes logs through the diagnostic setting below, so no
    // workspace shared key is read or stored in the environment.
    appLogsConfiguration: {
      destination: 'azure-monitor'
    }
  }
}

// Newest diagnosticSettings API supporting categoryGroup.
#disable-next-line use-recent-api-versions
resource appLogs 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'app-logs'
  scope: containerEnvironment
  properties: {
    workspaceId: logAnalytics.id
    logAnalyticsDestinationType: 'Dedicated'
    logs: [
      {
        categoryGroup: 'allLogs'
        enabled: true
      }
    ]
  }
}

@description('Container Apps environment resource ID.')
output environmentId string = containerEnvironment.id
