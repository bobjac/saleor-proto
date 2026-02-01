# AI Search End-to-End Tests

This directory contains end-to-end tests for the AI Search POC.

## Test Options

| Environment | Guide | Use Case |
|-------------|-------|----------|
| **Local (Docker)** | This file | Development, quick testing |
| **Azure** | [AZURE-E2E.md](./AZURE-E2E.md) | CI/CD, production-like testing |

## Quick Start (Local)

### Bash Script (Simplest)

```bash
# Make executable
chmod +x test/e2e_test.sh

# Run full test suite (sets up, tests, cleans up)
./test/e2e_test.sh

# Skip setup if services are already running
./test/e2e_test.sh --skip-setup

# Keep services running after tests
./test/e2e_test.sh --skip-cleanup

# Both options
./test/e2e_test.sh --skip-setup --skip-cleanup
```

### Python/Pytest (More Detailed)

```bash
# Install test dependencies (if not already)
pip install pytest requests

# Run all tests
pytest test/test_e2e.py -v

# Run against already-running services
E2E_SKIP_SETUP=1 pytest test/test_e2e.py -v

# Keep services running after tests
E2E_SKIP_CLEANUP=1 pytest test/test_e2e.py -v

# Run specific test class
pytest test/test_e2e.py::TestAISearch -v

# Run specific test
pytest test/test_e2e.py::TestAISearch::test_basic_search -v

# Skip slow tests
pytest test/test_e2e.py -v -m "not slow"
```

## Test Files

| File | Description |
|------|-------------|
| `e2e_test.sh` | Bash script for quick end-to-end testing |
| `test_e2e.py` | Python/pytest test suite with detailed assertions |
| `README.md` | This file |

## What Gets Tested

### Health Checks
- GraphQL endpoint accessibility
- PostgreSQL connection
- Redis connection
- pgvector extension
- Celery worker status

### Data Layer
- Channels exist
- Products seeded correctly
- Required fields present

### AI Search
- Basic search functionality
- Natural language queries
- Relevance scoring
- Intent parsing
- Empty/special character handling
- Invalid input handling

### Embeddings
- Model accessibility
- Task queuing

### Integration
- Full search flow (list products → search → verify results)

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `E2E_API_URL` | `http://localhost:8000` | API URL to test against |
| `E2E_SKIP_SETUP` | `false` | Skip Docker setup |
| `E2E_SKIP_CLEANUP` | `false` | Skip cleanup after tests |

## Test Output

The bash script provides colored output:

```
[INFO] Setting up infrastructure...
[PASS] GraphQL endpoint is accessible
[FAIL] Some test failed - reason
[WARN] Warning message
[SKIP] Skipped test

========================================
 Test Summary
========================================

  Passed:  15
  Failed:  0
  Skipped: 1
```

## Troubleshooting

### Tests fail to connect

```bash
# Check if services are running
docker-compose ps

# Check API logs
docker-compose logs api

# Restart services
docker-compose down -v
docker-compose up -d
```

### GraphQL errors

```bash
# Test GraphQL manually
curl -X POST http://localhost:8000/graphql/ \
  -H "Content-Type: application/json" \
  -d '{"query": "{ products(channel: \"default-channel\", first: 1) { edges { node { name } } } }"}'
```

### Database issues

```bash
# Reset database
docker-compose down -v
docker-compose up -d db redis
docker-compose exec api python manage.py migrate
docker-compose exec api python scripts/seed_data.py
```

## CI/CD Integration

### GitHub Actions Example

```yaml
name: E2E Tests

on: [push, pull_request]

jobs:
  e2e:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up environment
        run: |
          cp .env.example .env
          echo "AI_SEARCH_PROVIDER=mock" >> .env
      
      - name: Run E2E tests
        run: |
          chmod +x test/e2e_test.sh
          ./test/e2e_test.sh
```

### Local CI Simulation

```bash
# Run in CI mode (no interaction, clean environment)
docker-compose down -v
./test/e2e_test.sh
echo "Exit code: $?"
```

---

## Azure E2E Testing

For running E2E tests in Azure (recommended for CI/CD):

📖 **See [AZURE-E2E.md](./AZURE-E2E.md)** for complete instructions.

### Quick Start (GitHub Actions)

1. Configure secrets in your repository:
   - `AZURE_CREDENTIALS` - Service principal JSON
   - `AZURE_SUBSCRIPTION_ID` - Your subscription
   - `AZURE_OPENAI_API_KEY` - Azure OpenAI key

2. Configure variables:
   - `AZURE_LOCATION` - Region (e.g., `eastus`)
   - `AZURE_OPENAI_ENDPOINT` - Your OpenAI endpoint

3. Run the workflow:
   ```bash
   gh workflow run e2e-azure.yml -f environment=dev
   ```

The workflow will:
- Deploy all Azure infrastructure
- Build and push container image
- Deploy to Container Apps
- Run E2E tests
- Clean up resources (optional)
