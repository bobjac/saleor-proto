"""
PostgreSQL Flexible Server Module - With pgvector Extension
===========================================================
Deploys PostgreSQL with pgvector for vector similarity search.
"""

@description('PostgreSQL server name')
param name string

@description('Location for the resource')
param location string

@description('Tags for the resource')
param tags object

@description('Administrator login name')
@secure()
param administratorLogin string

@description('Administrator password')
@secure()
param administratorPassword string

@description('Key Vault name for storing connection string')
param keyVaultName string

@description('SKU name for the server')
param skuName string = 'Standard_B2ms'

@description('Storage size in GB')
param storageSizeGB int = 32

@description('Enable high availability')
param enableHA bool = false

@description('Enable pgvector extension')
param enablePgVector bool = true

@description('Database names to create')
param databases array = ['saleor']

@description('PostgreSQL version')
param version string = '16'

// PostgreSQL Flexible Server
resource postgres 'Microsoft.DBforPostgreSQL/flexibleServers@2023-12-01-preview' = {
  name: name
  location: location
  tags: tags
  sku: {
    name: skuName
    tier: contains(skuName, 'B') ? 'Burstable' : 'GeneralPurpose'
  }
  properties: {
    version: version
    administratorLogin: administratorLogin
    administratorLoginPassword: administratorPassword
    storage: {
      storageSizeGB: storageSizeGB
      autoGrow: 'Enabled'
    }
    backup: {
      backupRetentionDays: 7
      geoRedundantBackup: enableHA ? 'Enabled' : 'Disabled'
    }
    highAvailability: {
      mode: enableHA ? 'ZoneRedundant' : 'Disabled'
    }
    authConfig: {
      activeDirectoryAuth: 'Disabled'
      passwordAuth: 'Enabled'
    }
  }
}

// Firewall rule - Allow Azure services
resource firewallRule 'Microsoft.DBforPostgreSQL/flexibleServers/firewallRules@2023-12-01-preview' = {
  parent: postgres
  name: 'AllowAzureServices'
  properties: {
    startIpAddress: '0.0.0.0'
    endIpAddress: '0.0.0.0'
  }
}

// Server configurations for pgvector
resource pgVectorConfig 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2023-12-01-preview' = if (enablePgVector) {
  parent: postgres
  name: 'azure.extensions'
  properties: {
    value: 'VECTOR,PG_TRGM,UNACCENT'
    source: 'user-override'
  }
}

resource sharedPreloadLibraries 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2023-12-01-preview' = if (enablePgVector) {
  parent: postgres
  name: 'shared_preload_libraries'
  properties: {
    value: 'pg_stat_statements'
    source: 'user-override'
  }
}

// Databases
resource database 'Microsoft.DBforPostgreSQL/flexibleServers/databases@2023-12-01-preview' = [for db in databases: {
  parent: postgres
  name: db
}]

// Store connection string in Key Vault
resource keyVault 'Microsoft.KeyVault/vaults@2023-07-01' existing = {
  name: keyVaultName
}

resource connectionStringSecret 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'postgres-connection-string'
  properties: {
    value: 'postgresql://${administratorLogin}:${administratorPassword}@${postgres.properties.fullyQualifiedDomainName}:5432/${databases[0]}?sslmode=require'
  }
}

// Outputs
output id string = postgres.id
output name string = postgres.name
output fqdn string = postgres.properties.fullyQualifiedDomainName
