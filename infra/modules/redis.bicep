"""
Redis Cache Module - For Caching and Sessions
==============================================
Deploys Azure Cache for Redis for search result caching.
"""

@description('Redis cache name')
param name string

@description('Location for the resource')
param location string

@description('Tags for the resource')
param tags object

@description('Key Vault name for storing connection string')
param keyVaultName string

@description('SKU name (Basic, Standard, Premium)')
@allowed(['Basic', 'Standard', 'Premium'])
param skuName string = 'Standard'

@description('SKU capacity (0-6 for Basic/Standard, 1-5 for Premium)')
param capacity int = 0

// Redis Cache
resource redis 'Microsoft.Cache/redis@2024-03-01' = {
  name: name
  location: location
  tags: tags
  properties: {
    sku: {
      name: skuName
      family: skuName == 'Premium' ? 'P' : 'C'
      capacity: capacity
    }
    enableNonSslPort: false
    minimumTlsVersion: '1.2'
    publicNetworkAccess: 'Enabled'
    redisConfiguration: {
      'maxmemory-policy': 'allkeys-lru'
    }
  }
}

// Store connection string in Key Vault
resource keyVault 'Microsoft.KeyVault/vaults@2023-07-01' existing = {
  name: keyVaultName
}

resource redisConnectionSecret 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'redis-connection-string'
  properties: {
    value: '${redis.properties.hostName}:${redis.properties.sslPort},password=${redis.listKeys().primaryKey},ssl=True,abortConnect=False'
  }
}

resource redisUrlSecret 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'redis-url'
  properties: {
    value: 'rediss://:${redis.listKeys().primaryKey}@${redis.properties.hostName}:${redis.properties.sslPort}/0'
  }
}

// Outputs
output id string = redis.id
output name string = redis.name
output hostname string = redis.properties.hostName
output port int = redis.properties.sslPort
