"""
Azure OpenAI Module - Embeddings & Intent Parsing
=================================================
Deploys Azure OpenAI with text-embedding-3-large and GPT-4o models.
"""

@description('Azure OpenAI account name')
param name string

@description('Location for the resource')
param location string

@description('Tags for the resource')
param tags object

@description('Key Vault name for storing secrets')
param keyVaultName string

@description('Model deployments configuration')
param deployments array = []

// Azure OpenAI Account
resource openai 'Microsoft.CognitiveServices/accounts@2024-04-01-preview' = {
  name: name
  location: location
  tags: tags
  kind: 'OpenAI'
  sku: {
    name: 'S0'
  }
  properties: {
    customSubDomainName: name
    publicNetworkAccess: 'Enabled'
    networkAcls: {
      defaultAction: 'Allow'
    }
  }
}

// Model Deployments
resource deployment 'Microsoft.CognitiveServices/accounts/deployments@2024-04-01-preview' = [for d in deployments: {
  parent: openai
  name: d.name
  sku: {
    name: 'Standard'
    capacity: d.capacity
  }
  properties: {
    model: {
      format: 'OpenAI'
      name: d.model
      version: d.version
    }
    raiPolicyName: 'Microsoft.Default'
  }
}]

// Store API Key in Key Vault
resource keyVault 'Microsoft.KeyVault/vaults@2023-07-01' existing = {
  name: keyVaultName
}

resource openaiKeySecret 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'azure-openai-key'
  properties: {
    value: openai.listKeys().key1
  }
}

resource openaiEndpointSecret 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'azure-openai-endpoint'
  properties: {
    value: openai.properties.endpoint
  }
}

// Outputs
output id string = openai.id
output name string = openai.name
output endpoint string = openai.properties.endpoint
