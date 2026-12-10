using '../../deploy.bicep'
extends '../base.bicepparam'

param environment = 'prod'
param imageTag = 'set-at-deploy'
param enableApiManagement = true
param publisherEmail = readEnvironmentVariable('APIM_PUBLISHER_EMAIL')
param entraTenantId = readEnvironmentVariable('ENTRA_TENANT_ID')
param entraAudience = readEnvironmentVariable('ENTRA_AUDIENCE')
param promptLabel = 'production'
