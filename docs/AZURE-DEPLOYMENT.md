# Deploying the AI Search POC to Azure

This guide walks you through deploying the AI-Powered Product Search & Recommendations POC to Azure using the provided Bicep infrastructure-as-code templates.

## Prerequisites

- **Azure Subscription** with Owner or Contributor access
- **Azure CLI** installed and configured (`az login`)
- **Docker** (for building container images)
- **Azure OpenAI access** (request access at https://aka.ms/oai/access if needed)

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        Azure Resources                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────────┐    ┌─────────────────┐                    │
│  │  Azure OpenAI   │    │    Key Vault    │                    │
│  │  - Embeddings   │    │  - API Keys     │                    │
│  │  - GPT-4o       │    │  - Conn Strings │                    │
│  └────────┬────────┘    └────────┬────────┘                    │
│           │                      │                              │
│           ▼                      ▼                              │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │              Container Apps Environment                  │   │
│  │  ┌─────────────────┐    ┌─────────────────┐            │   │
│  │  │   Saleor API    │    │  Celery Worker  │            │   │
│  │  │   (GraphQL)     │    │  (AI Tasks)     │            │   │
│  │  └────────┬────────┘    └────────┬────────┘            │   │
│  └───────────┼──────────────────────┼──────────────────────┘   │
│              │                      │                          │
│              ▼                      ▼                          │
│  ┌─────────────────┐    ┌─────────────────┐                    │
│  │   PostgreSQL    │    │   Redis Cache   │                    │
│  │   + pgvector    │    │   (Task Queue)  │                    │
│  └─────────────────┘    └─────────────────┘                    │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## Step 1: Initial Azure Setup

### Login to Azure

```bash
# Login to Azure
az login

# Set your subscription
az account set --subscription "Your Subscription Name"

# Verify
az account show
```

### Create a Resource Group for Secrets (Optional)

If you want to store PostgreSQL credentials in a pre-existing Key Vault:

```bash
# Create resource group for shared secrets
az group create --name rg-saleor-secrets --location eastus

# Create Key Vault
az keyvault create \
  --name kv-saleor-secrets \
  --resource-group rg-saleor-secrets \
  --location eastus

# Store PostgreSQL admin credentials
az keyvault secret set \
  --vault-name kv-saleor-secrets \
  --name postgres-admin-user \
  --value "saboradmin"

az keyvault secret set \
  --vault-name kv-saleor-secrets \
  --name postgres-admin-password \
  --value "$(openssl rand -base64 24)"
```

---

## Step 2: Deploy Infrastructure with Bicep

### Review the Bicep Templates

The infrastructure is defined in `/infra/`:

```
infra/
├── main.bicep              # Main orchestration
├── parameters.dev.json     # Development parameters
├── parameters.prod.json    # Production parameters
└── modules/
    ├── azure-openai.bicep  # Azure OpenAI with models
    ├── postgres.bicep      # PostgreSQL + pgvector
    ├── redis.bicep         # Redis Cache
    ├── key-vault.bicep     # Secret management
    └── container-apps.bicep # Container Apps
```

### Update Parameters

Edit `infra/parameters.dev.json` with your subscription details:

```json
{
  "$schema": "https://schema.management.azure.com/schemas/2019-04-01/deploymentParameters.json#",
  "contentVersion": "1.0.0.0",
  "parameters": {
    "environment": {
      "value": "dev"
    },
    "location": {
      "value": "eastus"
    },
    "baseName": {
      "value": "saleor"
    },
    "postgresAdminUser": {
      "value": "saboradmin"
    },
    "postgresAdminPassword": {
      "value": "YourSecurePassword123!"
    },
    "enableHA": {
      "value": false
    }
  }
}
```

> **Security Note**: For production, use Key Vault references instead of plain text passwords.

### Deploy the Infrastructure

```bash
cd /Users/bobjacobs/work/src/github.com/bobjac/saleor-proto/infra

# Deploy to Azure (takes 15-20 minutes)
az deployment sub create \
  --location eastus \
  --template-file main.bicep \
  --parameters parameters.dev.json \
  --name saleor-ai-search-deployment

# Get deployment outputs
az deployment sub show \
  --name saleor-ai-search-deployment \
  --query properties.outputs
```

### Verify Resources Created

```bash
# List resources in the new resource group
az resource list --resource-group rg-saleor-dev --output table
```

You should see:
- Azure OpenAI account
- PostgreSQL Flexible Server
- Redis Cache
- Container Apps Environment
- Key Vault
- Log Analytics Workspace

---

## Step 3: Enable pgvector Extension

After PostgreSQL is deployed, enable the pgvector extension:

```bash
# Get PostgreSQL server name from deployment
POSTGRES_SERVER=$(az deployment sub show \
  --name saleor-ai-search-deployment \
  --query properties.outputs.postgresHost.value -o tsv | cut -d'.' -f1)

# Connect and enable extension
az postgres flexible-server execute \
  --name $POSTGRES_SERVER \
  --resource-group rg-saleor-dev \
  --admin-user saboradmin \
  --admin-password "YourSecurePassword123!" \
  --database-name saleor \
  --querytext "CREATE EXTENSION IF NOT EXISTS vector;"
```

---

## Step 4: Build and Push Container Image

### Create Azure Container Registry (if needed)

```bash
# Create ACR
az acr create \
  --name saboracr \
  --resource-group rg-saleor-dev \
  --sku Basic \
  --admin-enabled true

# Get credentials
az acr credential show --name saboracr
```

### Build and Push Image

```bash
cd /Users/bobjacobs/work/src/github.com/bobjac/saleor-proto

# Login to ACR
az acr login --name saboracr

# Build and push
docker build -t saboracr.azurecr.io/saleor-ai-search:latest .
docker push saboracr.azurecr.io/saleor-ai-search:latest
```

---

## Step 5: Configure Container Apps

### Get Connection Strings from Key Vault

```bash
# Get Key Vault name
KV_NAME=$(az deployment sub show \
  --name saleor-ai-search-deployment \
  --query properties.outputs.keyVaultName.value -o tsv)

# View secrets
az keyvault secret list --vault-name $KV_NAME --output table
```

### Update Container App with Your Image

```bash
# Update Saleor API container
az containerapp update \
  --name saleor-api \
  --resource-group rg-saleor-dev \
  --image saboracr.azurecr.io/saleor-ai-search:latest

# Update Celery worker
az containerapp update \
  --name saleor-celery \
  --resource-group rg-saleor-dev \
  --image saboracr.azurecr.io/saleor-ai-search:latest
```

---

## Step 6: Initialize the Database

### Run Migrations

```bash
# Get API URL
API_URL=$(az containerapp show \
  --name saleor-api \
  --resource-group rg-saleor-dev \
  --query properties.configuration.ingress.fqdn -o tsv)

# Execute migration via Container Apps console
az containerapp exec \
  --name saleor-api \
  --resource-group rg-saleor-dev \
  --command "python manage.py migrate"

# Seed sample data
az containerapp exec \
  --name saleor-api \
  --resource-group rg-saleor-dev \
  --command "python scripts/seed_data.py"
```

---

## Step 7: Access Your Deployed Application

### Get the API URL

```bash
API_URL=$(az containerapp show \
  --name saleor-api \
  --resource-group rg-saleor-dev \
  --query properties.configuration.ingress.fqdn -o tsv)

echo "GraphQL Playground: https://$API_URL/graphql/"
```

### Test the Deployment

Open the GraphQL Playground URL and run:

```graphql
query {
  products(channel: "default-channel", first: 5) {
    edges {
      node {
        name
      }
    }
  }
}
```

```graphql
query {
  aiSearch(
    query: "comfortable running shoes"
    channel: "default-channel"
    first: 3
  ) {
    edges {
      node {
        product {
          name
        }
        relevanceScore
      }
    }
    usedFallback
  }
}
```

---

## Step 8: Monitor Your Application

### View Logs

```bash
# API logs
az containerapp logs show \
  --name saleor-api \
  --resource-group rg-saleor-dev \
  --follow

# Celery worker logs
az containerapp logs show \
  --name saleor-celery \
  --resource-group rg-saleor-dev \
  --follow
```

### Azure Portal Monitoring

1. Go to Azure Portal → Resource Group `rg-saleor-dev`
2. Open the **Log Analytics Workspace**
3. Run queries like:

```kusto
// Container App logs
ContainerAppConsoleLogs_CL
| where ContainerAppName_s == "saleor-api"
| project TimeGenerated, Log_s
| order by TimeGenerated desc
| take 100
```

### Application Insights (Optional)

To enable detailed tracing:

```bash
# Create Application Insights
az monitor app-insights component create \
  --app saleor-ai-insights \
  --resource-group rg-saleor-dev \
  --location eastus

# Get connection string
az monitor app-insights component show \
  --app saleor-ai-insights \
  --resource-group rg-saleor-dev \
  --query connectionString -o tsv
```

Add to Container App environment variables:
```bash
az containerapp update \
  --name saleor-api \
  --resource-group rg-saleor-dev \
  --set-env-vars "APPLICATIONINSIGHTS_CONNECTION_STRING=<connection-string>"
```

---

## Step 9: Scaling Configuration

### Auto-scaling Rules

The Container Apps are configured with HTTP-based auto-scaling. To adjust:

```bash
# Update scaling rules
az containerapp update \
  --name saleor-api \
  --resource-group rg-saleor-dev \
  --min-replicas 2 \
  --max-replicas 10 \
  --scale-rule-name http-scaling \
  --scale-rule-type http \
  --scale-rule-http-concurrency 100
```

### Manual Scaling

```bash
# Scale to specific replica count
az containerapp update \
  --name saleor-api \
  --resource-group rg-saleor-dev \
  --min-replicas 3 \
  --max-replicas 3
```

---

## Production Deployment Checklist

### Security

- [ ] Use Key Vault references for all secrets (not plain text parameters)
- [ ] Enable managed identity for Container Apps
- [ ] Configure private endpoints for PostgreSQL and Redis
- [ ] Enable SSL/TLS for all connections
- [ ] Set up WAF (Web Application Firewall) if needed
- [ ] Review and restrict CORS settings

### High Availability

- [ ] Use `parameters.prod.json` with `enableHA: true`
- [ ] Configure zone-redundant PostgreSQL
- [ ] Set minimum replicas ≥ 2 for Container Apps
- [ ] Enable geo-redundant backups

### Monitoring

- [ ] Set up Application Insights
- [ ] Configure alerts for errors and latency
- [ ] Set up cost alerts
- [ ] Enable diagnostic logging

### Performance

- [ ] Tune PostgreSQL HNSW index parameters
- [ ] Configure Redis for session caching
- [ ] Increase Azure OpenAI quota as needed
- [ ] Review Container App CPU/memory allocations

---

## Cost Estimation

| Resource | Dev (Est.) | Prod (Est.) |
|----------|-----------|-------------|
| Azure OpenAI (embeddings) | $5-20/mo | $50-200/mo |
| PostgreSQL Flexible (B2ms) | $50/mo | $200/mo (D4s) |
| Redis Cache (Standard) | $40/mo | $150/mo (Premium) |
| Container Apps | $20-50/mo | $100-300/mo |
| Key Vault | $1/mo | $1/mo |
| **Total** | **~$120/mo** | **~$500-850/mo** |

*Costs vary based on usage, region, and Azure pricing changes.*

---

## Cleanup

To delete all resources:

```bash
# Delete the resource group and all resources
az group delete --name rg-saleor-dev --yes --no-wait

# Verify deletion
az group list --query "[?name=='rg-saleor-dev']" --output table
```

---

## Troubleshooting

### Container App Won't Start

```bash
# Check container logs
az containerapp logs show --name saleor-api --resource-group rg-saleor-dev

# Check revision status
az containerapp revision list --name saleor-api --resource-group rg-saleor-dev
```

### Database Connection Issues

```bash
# Verify PostgreSQL firewall allows Azure services
az postgres flexible-server firewall-rule list \
  --resource-group rg-saleor-dev \
  --name $POSTGRES_SERVER

# Test connection from container
az containerapp exec \
  --name saleor-api \
  --resource-group rg-saleor-dev \
  --command "python -c \"import psycopg; print('OK')\""
```

### Azure OpenAI Quota Exceeded

```bash
# Check current quota
az cognitiveservices usage list \
  --resource-group rg-saleor-dev \
  --name oai-saleor-*

# Request quota increase via Azure Portal
```

### Redis Connection Issues

```bash
# Get Redis connection info
az redis show \
  --name redis-saleor-* \
  --resource-group rg-saleor-dev \
  --query "[hostName,sslPort]"
```
