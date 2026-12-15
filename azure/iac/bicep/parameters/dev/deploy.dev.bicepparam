using '../../deploy.bicep'
extends '../base.bicepparam'

param environment = 'dev'
param imageTag = 'latest'
param enableApiManagement = false
param promptLabel = 'development'
