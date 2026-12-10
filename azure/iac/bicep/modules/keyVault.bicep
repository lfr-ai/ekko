@description('Azure region.')
param location string

@description('Globally unique Key Vault name (3-24 characters).')
@minLength(3)
@maxLength(24)
param keyVaultName string

@description('Tags applied to all resources.')
param tags object

@description('Enable purge protection; irreversible once set, so reserve for production.')
param enablePurgeProtection bool = false

@description('Workload (granted Key Vault Secrets User) user-assigned managed identity name in this resource group.')
param workloadIdentityName string

@description('Log Analytics workspace ARM ID for audit logs.')
param logAnalyticsWorkspaceId string

@description('Secret name to value map; empty values are skipped.')
@secure()
param secrets object = {}

resource workloadIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2024-11-30' existing = {
  name: workloadIdentityName
}

var keyVaultSecretsUserRoleId = '4633458b-17de-408a-b874-0445c86b69e6'

resource keyVault 'Microsoft.KeyVault/vaults@2025-05-01' = {
  name: keyVaultName
  location: location
  tags: tags
  properties: {
    tenantId: subscription().tenantId
    sku: {
      family: 'A'
      name: 'standard'
    }
    enableRbacAuthorization: true
    enableSoftDelete: true
    softDeleteRetentionInDays: 90
    enablePurgeProtection: enablePurgeProtection ? true : null
    publicNetworkAccess: 'Enabled'
  }
}

resource secretEntries 'Microsoft.KeyVault/vaults/secrets@2025-05-01' = [
  for entry in filter(items(secrets), entry => !empty(entry.value)): {
    parent: keyVault
    name: entry.key
    properties: {
      value: entry.value
    }
  }
]

resource secretsUserAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: keyVault
  name: guid(keyVault.id, workloadIdentity.id, keyVaultSecretsUserRoleId)
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', keyVaultSecretsUserRoleId)
    principalId: workloadIdentity.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

// Newest diagnosticSettings API supporting categoryGroup.
#disable-next-line use-recent-api-versions
resource auditLogs 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'audit-logs'
  scope: keyVault
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    logs: [
      {
        categoryGroup: 'audit'
        enabled: true
      }
    ]
  }
}

@description('Key Vault URI used to build versionless secret references.')
output vaultUri string = keyVault.properties.vaultUri
