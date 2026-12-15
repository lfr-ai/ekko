@description('Azure region.')
param location string

@description('Base name for resources.')
param baseName string

@description('Log Analytics retention in days.')
@minValue(30)
@maxValue(730)
param retentionInDays int = 30

@description('Tags applied to all resources.')
param tags object

resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2025-07-01' = {
  name: '${baseName}-law'
  location: location
  tags: tags
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: retentionInDays
  }
}

resource appInsights 'Microsoft.Insights/components@2020-02-02' = {
  name: '${baseName}-appi'
  location: location
  kind: 'web'
  tags: tags
  properties: {
    Application_Type: 'web'
    WorkspaceResourceId: logAnalytics.id
    IngestionMode: 'LogAnalytics'
  }
}

@description('Log Analytics workspace resource ID.')
output workspaceId string = logAnalytics.id

@description('Log Analytics workspace name.')
output workspaceName string = logAnalytics.name

@description('Application Insights connection string.')
@secure()
output connectionString string = appInsights.properties.ConnectionString
