@description('Azure region.')
param location string

@description('Base name for resources.')
param baseName string

@description('Tags applied to all resources.')
param tags object

@description('Azure Managed Redis SKU, for example Balanced_B0 or Balanced_B1.')
param skuName string = 'Balanced_B0'

@description('Replicate data across nodes; disable only for non-production workloads.')
param highAvailability bool = true

@description('Existing Key Vault that receives the Redis connection string secret.')
param keyVaultName string

@description('Key Vault secret name for the Redis connection string.')
param connectionStringSecretName string

resource cluster 'Microsoft.Cache/redisEnterprise@2025-07-01' = {
  name: '${baseName}-amr'
  location: location
  tags: tags
  sku: {
    name: skuName
  }
  properties: {
    highAvailability: highAvailability ? 'Enabled' : 'Disabled'
    minimumTlsVersion: '1.2'
    publicNetworkAccess: 'Enabled'
  }
}

// EnterpriseCluster exposes a single proxy endpoint, so the app's
// non-cluster redis-py client and pub/sub fan-out work unchanged.
resource database 'Microsoft.Cache/redisEnterprise/databases@2025-07-01' = {
  parent: cluster
  name: 'default'
  properties: {
    clientProtocol: 'Encrypted'
    port: 10000
    clusteringPolicy: 'EnterpriseCluster'
    evictionPolicy: 'VolatileLRU'
    accessKeysAuthentication: 'Enabled'
  }
}

resource keyVault 'Microsoft.KeyVault/vaults@2025-05-01' existing = {
  name: keyVaultName
}

resource connectionString 'Microsoft.KeyVault/vaults/secrets@2025-05-01' = {
  parent: keyVault
  name: connectionStringSecretName
  properties: {
    value: 'rediss://:${database.listKeys().primaryKey}@${cluster.properties.hostName}:${database.properties.port}/0'
  }
}

@description('Azure Managed Redis host name.')
output hostName string = cluster.properties.hostName
