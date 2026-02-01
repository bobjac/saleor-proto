# Azure End-to-End Testing Guide

This guide explains how to run end-to-end tests for the AI Search POC in Azure.

## Overview

The Azure E2E test workflow:
1. Deploys infrastructure using Bicep (Azure OpenAI, PostgreSQL, Redis, Container Apps)
2. Builds and pushes the container image to Azure Container Registry
3. Deploys the application to Container Apps
4. Runs the E2E test suite against the deployed application
5. Cleans up resources (optional)

## Prerequisites

### 1. Azure Subscription

You need an Azure subscription with:
- Contributor access (or Owner for full control)
- Azure OpenAI access (request at https://aka.ms/oai/access)

### 2. Azure Service Principal

Create a service principal for GitHub Actions:

```bash
# Create service principal with Contributor role
az ad sp create-for-rbac \
  --name "github-actions-saleor-e2e" \
  --role contributor \
  --scopes /subscriptions/<SUBSCRIPTION_ID> \
  --sdk-auth

# Save the JSON output - you'll need it for GitHub secrets
```

### 3. Azure OpenAI Resource (Optional)

If you want to use an existing Azure OpenAI resource:

```bash
# Get endpoint
az cognitiveservices account show \
  --name <YOUR_OPENAI_RESOURCE> \
  --resource-group <YOUR_RG> \
  --query properties.endpoint -o tsv

# Get key
az cognitiveservices account keys list \
  --name <YOUR_OPENAI_RESOURCE> \
  --resource-group <YOUR_RG> \
  --query key1 -o tsv
```

## GitHub Setup

### Required Secrets

Go to your repository → Settings → Secrets and variables → Actions → Secrets:

| Secret | Description | Example |
|--------|-------------|---------|
| `AZURE_CREDENTIALS` | Service principal JSON | `{"clientId":"...","clientSecret":"...","subscriptionId":"...","tenantId":"..."}` |
| `AZURE_SUBSCRIPTION_ID` | Your subscription ID | `12345678-1234-1234-1234-123456789012` |
| `AZURE_OPENAI_API_KEY` | Azure OpenAI API key | `abc123...` |
| `POSTGRES_PASSWORD` | PostgreSQL admin password (optional) | `P@ssw0rd123!` |

### Required Variables

Go to repository → Settings → Secrets and variables → Actions → Variables:

| Variable | Description | Example |
|----------|-------------|---------|
| `AZURE_LOCATION` | Azure region | `eastus` |
| `AZURE_OPENAI_ENDPOINT` | Azure OpenAI endpoint URL | `https://your-instance.openai.azure.com/` |

## Running the E2E Tests

### Option 1: GitHub Actions UI

1. Go to your repository → Actions → "Azure E2E Deployment & Test"
2. Click "Run workflow"
3. Select options:
   - **Environment**: `dev` or `staging`
   - **Skip cleanup**: Check to keep resources after tests
   - **Run tests only**: Check to test against existing deployment
4. Click "Run workflow"

### Option 2: GitHub CLI

```bash
# Full deployment and test
gh workflow run e2e-azure.yml -f environment=dev

# Keep resources after tests
gh workflow run e2e-azure.yml -f environment=dev -f skip_cleanup=true

# Run tests only (against existing deployment)
gh workflow run e2e-azure.yml -f run_tests_only=true

# Watch the workflow
gh run watch
```

### Option 3: Manual Azure Deployment + Local Tests

If you prefer to deploy manually and run tests locally:

```bash
# 1. Deploy infrastructure
cd infra
az deployment sub create \
  --location eastus \
  --template-file main.bicep \
  --parameters parameters.dev.json

# 2. Build and push container
az acr login --name <your-acr>
docker build -t <your-acr>.azurecr.io/saleor-ai-search:latest .
docker push <your-acr>.azurecr.io/saleor-ai-search:latest

# 3. Get API URL
API_URL=$(az containerapp show \
  --name saleor-api \
  --resource-group rg-saleor-dev \
  --query properties.configuration.ingress.fqdn -o tsv)

# 4. Run tests locally
E2E_API_URL=https://$API_URL E2E_SKIP_SETUP=1 pytest test/test_e2e.py -v
```

## Workflow Configuration

### Trigger Options

The workflow can be triggered:

1. **Manually** via `workflow_dispatch` (default)
2. **On push to main** (uncomment in workflow file)
3. **On schedule** (add cron trigger)

To enable automatic triggers, edit `.github/workflows/e2e-azure.yml`:

```yaml
on:
  workflow_dispatch:
    # ... existing config ...
  
  # Uncomment to trigger on push
  push:
    branches: [main]
    paths:
      - 'saleor/**'
      - 'infra/**'
  
  # Add scheduled runs
  schedule:
    - cron: '0 6 * * *'  # Daily at 6 AM UTC
```

### Environment Configuration

The workflow supports multiple environments:

| Environment | Resource Group | Use Case |
|-------------|----------------|----------|
| `dev` | `rg-saleor-dev-e2e` | Development testing |
| `staging` | `rg-saleor-staging-e2e` | Pre-production testing |

### Cost Control

To minimize Azure costs:

1. **Enable cleanup** (default): Resources are deleted after tests
2. **Use Basic/Burstable tiers**: The workflow uses cost-effective SKUs
3. **Monitor spending**: Set up Azure cost alerts

Estimated cost per E2E run (with cleanup): **~$5-10** depending on duration.

## Test Results

### Viewing Results

1. **GitHub Actions Summary**: 
   - Go to Actions → Select workflow run → Summary tab
   
2. **Test Artifacts**:
   - Download `e2e-test-results` artifact for detailed JUnit XML

3. **Application Logs**:
   ```bash
   az containerapp logs show \
     --name saleor-api-e2e \
     --resource-group rg-saleor-dev-e2e \
     --follow
   ```

### Test Categories

| Category | Tests | Description |
|----------|-------|-------------|
| Health Checks | 4 | GraphQL, PostgreSQL, Redis, pgvector |
| Data Layer | 3 | Channels, products, fields |
| AI Search | 7 | Basic, NL queries, intent, edge cases |
| Embeddings | 2 | Model access, task queuing |
| Integration | 1 | Full search flow |

## Troubleshooting

### Deployment Failures

**"Resource group creation failed"**
```bash
# Check if you have permission
az group create --name test-rg --location eastus --dry-run

# Check subscription quota
az vm list-usage --location eastus
```

**"Container image push failed"**
```bash
# Verify ACR access
az acr login --name <acr-name>
az acr repository list --name <acr-name>
```

**"Container App deployment failed"**
```bash
# Check Container Apps environment
az containerapp env list --resource-group <rg-name>

# Check deployment logs
az containerapp logs show --name saleor-api-e2e --resource-group <rg-name>
```

### Test Failures

**"Connection refused"**
- Check if Container App is running
- Verify ingress is configured as external
- Check if the app finished starting

**"GraphQL errors"**
- Verify database migrations ran
- Check if sample data was seeded
- Review Container App logs

**"AI Search returns no results"**
- Verify Azure OpenAI credentials
- Check if embeddings were generated
- Review Celery worker logs (if deployed)

### Cleanup Issues

**"Resource group deletion stuck"**
```bash
# Force delete
az group delete --name <rg-name> --yes --force-deletion-types Microsoft.Compute/virtualMachines
```

**"Resources still exist after cleanup"**
- Deletion is asynchronous - wait 5-10 minutes
- Check for resource locks
- Manually delete in Azure Portal

## Advanced Configuration

### Using Existing Infrastructure

To test against existing Azure resources:

1. Set `E2E_API_URL` in repository variables
2. Run workflow with "Run tests only" option

### Custom Test Configuration

Create a `.env.e2e` file for custom settings:

```bash
E2E_API_URL=https://your-app.azurecontainerapps.io
E2E_CHANNEL_SLUG=custom-channel
E2E_TIMEOUT=60
```

### Adding New Tests

Add tests to `test/test_e2e.py`:

```python
class TestCustom:
    def test_my_feature(self, graphql_client):
        response = graphql_client.query("""
            query {
                myFeature {
                    field
                }
            }
        """)
        assert not response.has_errors
```

## Cost Optimization

### Reducing Costs

1. **Use smaller SKUs** in `infra/parameters.dev.json`
2. **Reduce test duration** by skipping slow tests: `-m "not slow"`
3. **Always cleanup** unless debugging
4. **Use spot instances** for Container Apps (if supported)

### Cost Monitoring

```bash
# View resource costs
az consumption usage list \
  --start-date 2026-01-01 \
  --end-date 2026-01-31 \
  --query "[?contains(instanceName, 'saleor')]"

# Set up budget alert
az consumption budget create \
  --budget-name "E2E-Testing-Budget" \
  --amount 100 \
  --category Cost \
  --time-grain Monthly
```

## Security Notes

1. **Secrets**: Never commit secrets to the repository
2. **Service Principal**: Use least-privilege permissions
3. **Network**: Consider private endpoints for production
4. **Cleanup**: Always delete test resources to avoid exposure

## Support

- Review [LOCAL-SETUP.md](./LOCAL-SETUP.md) for local testing
- Check [AZURE-DEPLOYMENT.md](../docs/AZURE-DEPLOYMENT.md) for manual deployment
- Open an issue for bugs or questions
