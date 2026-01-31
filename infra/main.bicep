"""
AI-Powered Search & Recommendations - Main Infrastructure
=========================================================
Deployment: az deployment sub create -l eastus -f main.bicep -p parameters.json
"""

targetScope = 'subscription'

// Parameters
@description('Environment name (dev, staging, prod)')
@allowed(['dev', 'staging', 'prod'])
param environment string = 'dev'

@description('Azure region for all resources')
param location string = 'eastus'

@description('Base name for resources')
@minLength(3)
@maxLength(20)
param baseName string = 'saleor'

@description('PostgreSQL admin username')
@secure()
param postgresAdminUser string

@description('PostgreSQL admin password')
@secure()
param postgresAdminPassword string

@description('Enable high availability for production')
param enableHA bool = environment == 'prod'

@description('Tags for all resources')
param tags object = {
  project: 'saleor-ai-search'
  environment: environment
  managedBy: 'bicep'
}

// Variables
var resourceGroupName = 'rg-${baseName}-${environment}'
var uniqueSuffix = uniqueString(subscription().subscriptionId, baseName, environment)

// Resource Group
resource rg 'Microsoft.Resources/resourceGroups@2024-03-01' = {
  name: resourceGroupName
  location: location
  tags: tags
}

// Key Vault (deployed first for secret management)
module keyVault 'modules/key-vault.bicep' = {
  scope: rg
  name: 'keyVault'
  params: {
    name: 'kv-${baseName}-${uniqueSuffix}'
    location: location
    tags: tags
  }
}

// Azure OpenAI
module openai 'modules/azure-openai.bicep' = {
  scope: rg
  name: 'azureOpenAI'
  params: {
    name: 'oai-${baseName}-${uniqueSuffix}'
    location: location
    tags: tags
    keyVaultName: keyVault.outputs.name
    deployments: [
      {
        name: 'text-embedding-3-large'
        model: 'text-embedding-3-large'
        version: '1'
        capacity: environment == 'prod' ? 120 : 30
      }
      {
        name: 'gpt-4o'
        model: 'gpt-4o'
        version: '2024-08-06'
        capacity: environment == 'prod' ? 40 : 10
      }
    ]
  }
}

// PostgreSQL Flexible Server with pgvector
module postgres 'modules/postgres.bicep' = {
  scope: rg
  name: 'postgres'
  params: {
    name: 'psql-${baseName}-${uniqueSuffix}'
    location: location
    tags: tags
    administratorLogin: postgresAdminUser
    administratorPassword: postgresAdminPassword
    keyVaultName: keyVault.outputs.name
    skuName: environment == 'prod' ? 'Standard_D4s_v3' : 'Standard_B2ms'
    storageSizeGB: environment == 'prod' ? 256 : 32
    enableHA: enableHA
    enablePgVector: true
    databases: ['saleor']
  }
}

// Redis Cache
module redis 'modules/redis.bicep' = {
  scope: rg
  name: 'redis'
  params: {
    name: 'redis-${baseName}-${uniqueSuffix}'
    location: location
    tags: tags
    keyVaultName: keyVault.outputs.name
    skuName: environment == 'prod' ? 'Premium' : 'Standard'
    capacity: environment == 'prod' ? 1 : 0
  }
}

// Container Apps Environment
module containerApps 'modules/container-apps.bicep' = {
  scope: rg
  name: 'containerApps'
  params: {
    name: 'cae-${baseName}-${environment}'
    location: location
    tags: tags
    keyVaultName: keyVault.outputs.name
    openaiEndpoint: openai.outputs.endpoint
    postgresHost: postgres.outputs.fqdn
    redisHost: redis.outputs.hostname
    minReplicas: environment == 'prod' ? 2 : 1
    maxReplicas: environment == 'prod' ? 10 : 3
  }
}

// Outputs
output resourceGroupName string = rg.name
output keyVaultName string = keyVault.outputs.name
output openaiEndpoint string = openai.outputs.endpoint
output postgresHost string = postgres.outputs.fqdn
output redisHost string = redis.outputs.hostname
output containerAppsEnvironmentId string = containerApps.outputs.environmentId
