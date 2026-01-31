# AI Search Integration Guide

This guide covers running the AI-Powered Search & Recommendations POC locally.

## Prerequisites

- Docker and Docker Compose (recommended) OR:
  - Python 3.12+
  - PostgreSQL 14+ with pgvector extension
  - Redis
- Azure OpenAI or OpenAI API access

## Quick Start (Docker - Recommended)

The fastest way to run this POC:

```bash
# 1. Clone and enter the repo
cd saleor-proto

# 2. Copy environment file and add your API keys
cp .env.example .env
# Edit .env with your Azure OpenAI or OpenAI credentials

# 3. Start all services
docker-compose up -d

# 4. Run migrations
docker-compose exec api python manage.py migrate

# 5. Seed sample data
docker-compose exec api python scripts/seed_data.py

# 6. Access GraphQL Playground
open http://localhost:8000/graphql/
```

## Quick Start (Local Development)

```bash
# 1. Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Start PostgreSQL with pgvector (using Docker)
docker run -d --name postgres-pgvector \
  -e POSTGRES_USER=saleor \
  -e POSTGRES_PASSWORD=saleor \
  -e POSTGRES_DB=saleor_ai_search \
  -p 5432:5432 \
  pgvector/pgvector:pg16

# 4. Start Redis
docker run -d --name redis -p 6379:6379 redis:7-alpine

# 5. Copy and configure environment
cp .env.example .env
# Edit .env with your API keys

# 6. Load environment variables
source .env  # On Windows: use set commands or python-dotenv

# 7. Run migrations
python manage.py migrate

# 8. Seed sample data
python scripts/seed_data.py

# 9. Start the development server
python manage.py runserver

# 10. In another terminal, start Celery worker
celery -A saleor.celeryconf worker -Q ai-search -l info
```

## Step 1: Database Setup

### Enable pgvector Extension

```sql
-- Connect to your database and enable the extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Verify installation
SELECT * FROM pg_extension WHERE extname = 'vector';
```

### Run Migrations

```bash
# Generate migrations for AI search models
python manage.py makemigrations ai_search

# Apply migrations
python manage.py migrate
```

### Create Indexes

The module automatically creates HNSW indexes for efficient similarity search:

```sql
-- Automatically created by migration
CREATE INDEX IF NOT EXISTS ai_search_productembedding_embedding_idx
ON ai_search_productembedding 
USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 64);
```

## Step 2: Configure AI Provider

### Option A: Azure OpenAI (Recommended)

1. **Create Azure OpenAI Resource**

   ```bash
   az cognitiveservices account create \
     --name saleor-openai \
     --resource-group saleor-rg \
     --kind OpenAI \
     --sku S0 \
     --location eastus
   ```

2. **Deploy Models**

   ```bash
   # Deploy embedding model
   az cognitiveservices account deployment create \
     --name saleor-openai \
     --resource-group saleor-rg \
     --deployment-name text-embedding-3-large \
     --model-name text-embedding-3-large \
     --model-version 1 \
     --model-format OpenAI \
     --sku-capacity 30 \
     --sku-name Standard
   
   # Deploy chat model for intent parsing
   az cognitiveservices account deployment create \
     --name saleor-openai \
     --resource-group saleor-rg \
     --deployment-name gpt-4o \
     --model-name gpt-4o \
     --model-version 2024-08-06 \
     --model-format OpenAI \
     --sku-capacity 10 \
     --sku-name Standard
   ```

3. **Configure Environment**

   ```bash
   export AI_SEARCH_PROVIDER=azure_openai
   export AZURE_OPENAI_ENDPOINT=https://saleor-openai.openai.azure.com/
   export AZURE_OPENAI_API_KEY=your-api-key
   export AI_SEARCH_EMBEDDING_MODEL=text-embedding-3-large
   export AI_SEARCH_CHAT_MODEL=gpt-4o
   ```

### Option B: OpenAI

```bash
export AI_SEARCH_PROVIDER=openai
export OPENAI_API_KEY=sk-your-api-key
export AI_SEARCH_EMBEDDING_MODEL=text-embedding-3-large
export AI_SEARCH_CHAT_MODEL=gpt-4o
```

## Step 3: Configure Django Settings

Add to your `settings.py`:

```python
# Add to INSTALLED_APPS
INSTALLED_APPS = [
    ...
    "saleor.ai_search",
]

# AI Search Configuration
AI_SEARCH = {
    # Embedding settings
    "EMBEDDING_DIMENSIONS": 1536,
    "EMBEDDING_MODEL": os.environ.get("AI_SEARCH_EMBEDDING_MODEL", "text-embedding-3-large"),
    "CHAT_MODEL": os.environ.get("AI_SEARCH_CHAT_MODEL", "gpt-4o"),
    
    # Behavior
    "FALLBACK_THRESHOLD": float(os.environ.get("AI_SEARCH_FALLBACK_THRESHOLD", "0.5")),
    "MAX_QUERY_LENGTH": 500,
    "DEFAULT_RESULTS_LIMIT": 20,
    
    # Performance
    "BATCH_SIZE": 50,
    "CACHE_TTL_SECONDS": 3600,
    
    # Provider
    "PROVIDER": os.environ.get("AI_SEARCH_PROVIDER", "azure_openai"),
}

# Celery configuration for background tasks
CELERY_TASK_ROUTES = {
    "saleor.ai_search.tasks.*": {"queue": "ai-search"},
}
```

## Step 4: Register GraphQL Schema

Update your GraphQL schema to include AI Search:

```python
# saleor/graphql/schema.py

from saleor.graphql.ai_search.schema import (
    AISearchMutations,
    AISearchQueries,
)

class Query(
    ...
    AISearchQueries,
    graphene.ObjectType,
):
    pass

class Mutation(
    ...
    AISearchMutations,
    graphene.ObjectType,
):
    pass
```

## Step 5: Start Background Workers

### Celery Worker for AI Tasks

```bash
celery -A saleor worker -Q ai-search -l info --concurrency=2
```

### Docker Compose Addition

```yaml
# docker-compose.yml
services:
  celery-ai-search:
    build: .
    command: celery -A saleor worker -Q ai-search -l info --concurrency=2
    environment:
      - DATABASE_URL=${DATABASE_URL}
      - REDIS_URL=${REDIS_URL}
      - AZURE_OPENAI_ENDPOINT=${AZURE_OPENAI_ENDPOINT}
      - AZURE_OPENAI_API_KEY=${AZURE_OPENAI_API_KEY}
      - AI_SEARCH_PROVIDER=azure_openai
    depends_on:
      - redis
      - db
```

## Step 6: Generate Initial Embeddings

After deployment, generate embeddings for existing products:

```bash
# Management command (create this)
python manage.py generate_all_embeddings --channel=default-channel

# Or via Celery task
from saleor.ai_search.tasks import batch_generate_embeddings_task
from saleor.product.models import Product
from saleor.channel.models import Channel

channel = Channel.objects.get(slug="default-channel")
product_ids = list(Product.objects.values_list("id", flat=True))

# Process in batches
batch_size = 50
for i in range(0, len(product_ids), batch_size):
    batch = product_ids[i:i + batch_size]
    batch_generate_embeddings_task.delay(batch, channel.id)
```

## Step 7: Frontend Integration

### Storefront Search Integration

Replace your existing search with AI search:

```typescript
// Example React hook
import { useQuery, gql } from '@apollo/client';

const AI_SEARCH_QUERY = gql`
  query AISearch($query: String!, $channel: String!, $first: Int) {
    aiSearch(query: $query, channel: $channel, first: $first) {
      edges {
        node {
          product {
            id
            name
            slug
            thumbnail {
              url
            }
            pricing {
              priceRange {
                start {
                  gross {
                    amount
                    currency
                  }
                }
              }
            }
          }
          relevanceScore
        }
      }
      totalCount
      parsedIntent {
        keywords
        intent
        confidence
      }
      usedFallback
    }
  }
`;

export function useAISearch(query: string, channel: string) {
  return useQuery(AI_SEARCH_QUERY, {
    variables: { query, channel, first: 20 },
    skip: !query || query.length < 2,
  });
}
```

### Product Page Recommendations

```typescript
const SIMILAR_PRODUCTS_QUERY = gql`
  query SimilarProducts($id: ID!, $channel: String!) {
    product(id: $id, channel: $channel) {
      similarProducts(channel: $channel, first: 6) {
        edges {
          node {
            id
            name
            slug
            thumbnail { url }
          }
        }
      }
      frequentlyBoughtTogether(channel: $channel, first: 4) {
        edges {
          node {
            product {
              id
              name
              slug
            }
            confidenceScore
          }
        }
      }
    }
  }
`;
```

## Step 8: Monitoring Setup

### Application Insights (Azure)

```python
# settings.py
APPLICATIONINSIGHTS_CONNECTION_STRING = os.environ.get("APPLICATIONINSIGHTS_CONNECTION_STRING")

if APPLICATIONINSIGHTS_CONNECTION_STRING:
    from opencensus.ext.azure.log_exporter import AzureLogHandler
    
    LOGGING["handlers"]["azure"] = {
        "class": "opencensus.ext.azure.log_exporter.AzureLogHandler",
        "connection_string": APPLICATIONINSIGHTS_CONNECTION_STRING,
    }
    LOGGING["loggers"]["saleor.ai_search"]["handlers"].append("azure")
```

### Custom Metrics

```python
# Track in your code
from saleor.ai_search.metrics import track_search_metrics

track_search_metrics(
    query=query,
    results_count=len(results),
    confidence=intent.confidence,
    used_fallback=used_fallback,
    latency_ms=elapsed_ms,
)
```

## Infrastructure Deployment

### Using Bicep (Azure)

```bash
# Deploy all infrastructure
cd infra
az deployment sub create \
  --location eastus \
  --template-file main.bicep \
  --parameters parameters.dev.json
```

### Resources Created

- Azure OpenAI account with deployed models
- PostgreSQL Flexible Server with pgvector
- Redis Cache for queuing and caching
- Container Apps for API and workers
- Key Vault for secrets management

## Troubleshooting

### Issue: Embeddings Not Generating

1. Check Celery worker is running:
   ```bash
   celery -A saleor inspect active
   ```

2. Check task queue:
   ```bash
   celery -A saleor inspect reserved
   ```

3. Review logs:
   ```bash
   docker logs celery-ai-search | grep ERROR
   ```

### Issue: Search Returns No Results

1. Verify embeddings exist:
   ```python
   from saleor.ai_search.models import ProductEmbedding
   ProductEmbedding.objects.count()
   ```

2. Check AI provider connectivity:
   ```python
   from saleor.ai_search.plugins.azure_openai import AzureOpenAIPlugin
   plugin = AzureOpenAIPlugin()
   # Test embedding generation
   ```

### Issue: High API Costs

1. Enable caching in settings
2. Reduce embedding regeneration frequency
3. Use batch processing for updates
4. Consider smaller embedding model

## Performance Tuning

### PostgreSQL

```sql
-- Increase work_mem for vector operations
SET work_mem = '256MB';

-- Tune HNSW index parameters
ALTER INDEX ai_search_productembedding_embedding_idx 
SET (ef_search = 100);
```

### Application

```python
AI_SEARCH = {
    # Increase batch size for bulk operations
    "BATCH_SIZE": 100,
    
    # Longer cache for stable catalogs
    "CACHE_TTL_SECONDS": 7200,
    
    # Lower threshold means more AI results
    "FALLBACK_THRESHOLD": 0.4,
}
```

## Security Considerations

1. **API Keys**: Store in Key Vault, not environment variables
2. **Query Logging**: Anonymize user data in logs
3. **Rate Limiting**: Implement per-user search limits
4. **Input Validation**: Sanitize search queries

## Support

For issues specific to this module:
- Check the [README](./README.md) for common solutions
- Review test cases for expected behavior
- Open an issue with reproduction steps
