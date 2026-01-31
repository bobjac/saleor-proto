"""
Container Apps Module - Application Hosting
===========================================
Deploys Azure Container Apps for Saleor API and Celery workers.
"""

@description('Container Apps Environment name')
param name string

@description('Location for the resource')
param location string

@description('Tags for the resource')
param tags object

@description('Key Vault name for retrieving secrets')
param keyVaultName string

@description('Azure OpenAI endpoint')
param openaiEndpoint string

@description('PostgreSQL host')
param postgresHost string

@description('Redis host')
param redisHost string

@description('Minimum number of replicas')
param minReplicas int = 1

@description('Maximum number of replicas')
param maxReplicas int = 10

// Log Analytics Workspace
resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: 'log-${name}'
  location: location
  tags: tags
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: 30
  }
}

// Container Apps Environment
resource environment 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: name
  location: location
  tags: tags
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logAnalytics.properties.customerId
        sharedKey: logAnalytics.listKeys().primarySharedKey
      }
    }
    workloadProfiles: [
      {
        name: 'Consumption'
        workloadProfileType: 'Consumption'
      }
    ]
  }
}

// Reference Key Vault
resource keyVault 'Microsoft.KeyVault/vaults@2023-07-01' existing = {
  name: keyVaultName
}

// Saleor API Container App
resource saleorApi 'Microsoft.App/containerApps@2024-03-01' = {
  name: 'saleor-api'
  location: location
  tags: tags
  properties: {
    managedEnvironmentId: environment.id
    configuration: {
      ingress: {
        external: true
        targetPort: 8000
        transport: 'http'
        corsPolicy: {
          allowedOrigins: ['*']
          allowedMethods: ['GET', 'POST', 'OPTIONS']
          allowedHeaders: ['*']
        }
      }
      secrets: [
        {
          name: 'postgres-connection-string'
          keyVaultUrl: '${keyVault.properties.vaultUri}secrets/postgres-connection-string'
          identity: 'system'
        }
        {
          name: 'redis-url'
          keyVaultUrl: '${keyVault.properties.vaultUri}secrets/redis-url'
          identity: 'system'
        }
        {
          name: 'azure-openai-key'
          keyVaultUrl: '${keyVault.properties.vaultUri}secrets/azure-openai-key'
          identity: 'system'
        }
      ]
    }
    template: {
      containers: [
        {
          name: 'saleor-api'
          image: 'ghcr.io/saleor/saleor:latest'
          resources: {
            cpu: json('1.0')
            memory: '2Gi'
          }
          env: [
            { name: 'DATABASE_URL', secretRef: 'postgres-connection-string' }
            { name: 'REDIS_URL', secretRef: 'redis-url' }
            { name: 'AZURE_OPENAI_API_KEY', secretRef: 'azure-openai-key' }
            { name: 'AZURE_OPENAI_ENDPOINT', value: openaiEndpoint }
            { name: 'AI_SEARCH_PROVIDER', value: 'azure_openai' }
            { name: 'AI_SEARCH_EMBEDDING_MODEL', value: 'text-embedding-3-large' }
            { name: 'AI_SEARCH_CHAT_MODEL', value: 'gpt-4o' }
          ]
        }
      ]
      scale: {
        minReplicas: minReplicas
        maxReplicas: maxReplicas
        rules: [
          {
            name: 'http-scaling'
            http: {
              metadata: {
                concurrentRequests: '100'
              }
            }
          }
        ]
      }
    }
  }
  identity: {
    type: 'SystemAssigned'
  }
}

// Celery Worker Container App
resource celeryWorker 'Microsoft.App/containerApps@2024-03-01' = {
  name: 'saleor-celery'
  location: location
  tags: tags
  properties: {
    managedEnvironmentId: environment.id
    configuration: {
      secrets: [
        {
          name: 'postgres-connection-string'
          keyVaultUrl: '${keyVault.properties.vaultUri}secrets/postgres-connection-string'
          identity: 'system'
        }
        {
          name: 'redis-url'
          keyVaultUrl: '${keyVault.properties.vaultUri}secrets/redis-url'
          identity: 'system'
        }
        {
          name: 'azure-openai-key'
          keyVaultUrl: '${keyVault.properties.vaultUri}secrets/azure-openai-key'
          identity: 'system'
        }
      ]
    }
    template: {
      containers: [
        {
          name: 'celery-worker'
          image: 'ghcr.io/saleor/saleor:latest'
          command: ['celery', '-A', 'saleor', 'worker', '-Q', 'ai-search', '-l', 'info']
          resources: {
            cpu: json('0.5')
            memory: '1Gi'
          }
          env: [
            { name: 'DATABASE_URL', secretRef: 'postgres-connection-string' }
            { name: 'REDIS_URL', secretRef: 'redis-url' }
            { name: 'AZURE_OPENAI_API_KEY', secretRef: 'azure-openai-key' }
            { name: 'AZURE_OPENAI_ENDPOINT', value: openaiEndpoint }
            { name: 'AI_SEARCH_PROVIDER', value: 'azure_openai' }
            { name: 'AI_SEARCH_EMBEDDING_MODEL', value: 'text-embedding-3-large' }
          ]
        }
      ]
      scale: {
        minReplicas: 1
        maxReplicas: 5
        rules: [
          {
            name: 'queue-scaling'
            custom: {
              type: 'azure-queue'
              metadata: {
                queueName: 'ai-search'
                queueLength: '10'
              }
            }
          }
        ]
      }
    }
  }
  identity: {
    type: 'SystemAssigned'
  }
}

// Role assignment for Key Vault access (API)
resource apiKeyVaultRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(keyVault.id, saleorApi.id, 'Key Vault Secrets User')
  scope: keyVault
  properties: {
    principalId: saleorApi.identity.principalId
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '4633458b-17de-408a-b874-0445c86b69e6')
    principalType: 'ServicePrincipal'
  }
}

// Role assignment for Key Vault access (Celery)
resource celeryKeyVaultRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(keyVault.id, celeryWorker.id, 'Key Vault Secrets User')
  scope: keyVault
  properties: {
    principalId: celeryWorker.identity.principalId
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '4633458b-17de-408a-b874-0445c86b69e6')
    principalType: 'ServicePrincipal'
  }
}

// Outputs
output environmentId string = environment.id
output apiUrl string = 'https://${saleorApi.properties.configuration.ingress.fqdn}'
