@description('Azure region.')
param location string

@description('Base name for resources.')
param baseName string

@description('Tags applied to all resources.')
param tags object

@description('Container Apps environment resource ID.')
param environmentId string

@description('User-assigned managed identity resource ID with AcrPull and Key Vault Secrets User.')
param identityId string

@description('Azure Container Registry login server.')
param acrLoginServer string

@description('Fully qualified image reference (tag or digest).')
param image string

@description('Key Vault URI holding the referenced secrets.')
param keyVaultUri string

@description('Plain environment variables as a name to value map.')
param settings object

@description('Secret-backed environment variables as an env var name to Key Vault secret name map.')
param keyVaultReferences object

@description('Container app ingress target port.')
param targetPort int = 8000

@description('Minimum replica count: 0 scales to zero when idle, 1 keeps the app warm.')
@minValue(0)
@maxValue(1)
param minReplicas int = 0

@description('CPU allocation per replica.')
param cpuCores string = '1.0'

@description('Memory allocation per replica.')
param memory string = '2Gi'

var secretEntries = items(keyVaultReferences)

resource containerApp 'Microsoft.App/containerApps@2025-07-01' = {
  name: '${baseName}-ca'
  location: location
  tags: tags
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${identityId}': {}
    }
  }
  properties: {
    environmentId: environmentId
    workloadProfileName: 'Consumption'
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: true
        targetPort: targetPort
        allowInsecure: false
        transport: 'auto'
      }
      registries: [
        {
          server: acrLoginServer
          identity: identityId
        }
      ]
      secrets: [
        for entry in secretEntries: {
          name: entry.value
          keyVaultUrl: '${keyVaultUri}secrets/${entry.value}'
          identity: identityId
        }
      ]
    }
    template: {
      containers: [
        {
          name: 'ekko'
          image: image
          env: concat(
            map(items(settings), entry => { name: entry.key, value: string(entry.value) }),
            map(secretEntries, entry => { name: entry.key, secretRef: entry.value })
          )
          resources: {
            cpu: json(cpuCores)
            memory: memory
          }
          probes: [
            {
              type: 'Startup'
              httpGet: {
                path: '/health'
                port: targetPort
              }
              periodSeconds: 5
              failureThreshold: 60
            }
            {
              type: 'Liveness'
              httpGet: {
                path: '/health'
                port: targetPort
              }
              periodSeconds: 30
            }
            {
              type: 'Readiness'
              httpGet: {
                path: '/readiness'
                port: targetPort
              }
              periodSeconds: 15
            }
          ]
        }
      ]
      scale: {
        minReplicas: minReplicas
        // Single instance by design: transcripts fan out in-process to this replica's clients.
        maxReplicas: 1
        rules: [
          {
            name: 'http-concurrency'
            http: {
              metadata: {
                concurrentRequests: '50'
              }
            }
          }
        ]
      }
    }
  }
}

@description('Container App resource ID.')
output containerAppId string = containerApp.id

@description('Container App name.')
output containerAppName string = containerApp.name

@description('Container App ingress FQDN.')
output containerAppFqdn string = containerApp.properties.configuration.ingress.fqdn
