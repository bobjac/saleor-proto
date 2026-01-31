# AI-Powered Product Search & Recommendations POC

A proof-of-concept implementation of AI-powered semantic search and personalized recommendations, built following Saleor's architecture patterns.

## 🚀 Quick Start

### Using Docker (Recommended)

```bash
# 1. Copy environment file
cp .env.example .env

# 2. Add your AI provider credentials to .env:
#    - For Azure OpenAI: AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_API_KEY
#    - For OpenAI: OPENAI_API_KEY

# 3. Start services
docker-compose up -d

# 4. Run database migrations
docker-compose exec api python manage.py migrate

# 5. Load sample data
docker-compose exec api python scripts/seed_data.py

# 6. Generate embeddings for products
docker-compose exec api python manage.py shell -c "
from saleor.ai_search.tasks import batch_generate_embeddings_task
from saleor.product.models import Product
from saleor.channel.models import Channel
channel = Channel.objects.get(slug='default-channel')
product_ids = list(Product.objects.values_list('id', flat=True))
batch_generate_embeddings_task.delay(product_ids, channel.id)
print('Embedding generation queued!')
"

# 7. Open GraphQL Playground
open http://localhost:8000/graphql/
```

### Local Development (without Docker)

```bash
# Prerequisites: PostgreSQL with pgvector, Redis running locally

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your credentials

# Run migrations
python manage.py migrate

# Seed sample data
python scripts/seed_data.py

# Start server
python manage.py runserver

# In another terminal, start Celery worker
celery -A saleor.celeryconf worker -Q ai-search -l info
```

## 🧪 Try It Out

Once running, open http://localhost:8000/graphql/ and try these queries:

### AI-Powered Search

```graphql
query {
  aiSearch(
    query: "comfortable shoes for running"
    channel: "default-channel"
    first: 5
  ) {
    edges {
      node {
        product {
          id
          name
          description
        }
        relevanceScore
      }
    }
    parsedIntent {
      keywords
      confidence
    }
    usedFallback
  }
}
```

### Similar Products

```graphql
query {
  products(channel: "default-channel", first: 1) {
    edges {
      node {
        id
        name
      }
    }
  }
}
```

### List All Products

```graphql
query {
  products(channel: "default-channel", first: 10) {
    edges {
      node {
        id
        name
        description
      }
    }
  }
}
```

## 📁 Project Structure

```
saleor-proto/
├── saleor/
│   ├── ai_search/           # ⭐ AI Search module
│   │   ├── models.py        # ProductEmbedding, SearchQuery, etc.
│   │   ├── embeddings.py    # Embedding generation service
│   │   ├── search.py        # Main AI search orchestration
│   │   ├── recommendations.py # Similar products, frequently bought together
│   │   ├── plugins/         # AI provider plugins (Azure OpenAI, OpenAI)
│   │   ├── tasks.py         # Celery background tasks
│   │   └── tests/           # Test suite
│   ├── graphql/
│   │   ├── ai_search/       # GraphQL API for AI features
│   │   └── schema.py        # Main GraphQL schema
│   ├── product/             # Stub product models
│   ├── account/             # Stub user models
│   ├── channel/             # Stub channel models
│   └── settings.py          # Django configuration
├── infra/                   # Azure Bicep infrastructure
├── docs/                    # Documentation
├── scripts/
│   ├── seed_data.py         # Sample data generator
│   └── init-db.sql          # PostgreSQL initialization
├── docker-compose.yml       # Local development setup
└── requirements.txt         # Python dependencies
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `AI_SEARCH_PROVIDER` | `azure_openai` or `openai` | `azure_openai` |
| `AZURE_OPENAI_ENDPOINT` | Azure OpenAI endpoint URL | - |
| `AZURE_OPENAI_API_KEY` | Azure OpenAI API key | - |
| `OPENAI_API_KEY` | OpenAI API key (if using openai provider) | - |
| `AI_SEARCH_EMBEDDING_MODEL` | Embedding model name | `text-embedding-3-large` |
| `AI_SEARCH_CHAT_MODEL` | Chat model for intent parsing | `gpt-4o` |
| `DATABASE_URL` | PostgreSQL connection string | - |
| `REDIS_URL` | Redis connection string | - |

## 🏗️ Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                      GraphQL API                              │
│  aiSearch() | similarProducts() | recommendations()           │
└──────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────┐
│                    Business Logic                             │
│  AISearchService | RecommendationEngine | EmbeddingService    │
└──────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────┐
│                     Plugin Layer                              │
│         AzureOpenAIPlugin    |    OpenAIPlugin               │
└──────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────┐
│              PostgreSQL + pgvector                            │
│         Vector similarity search with HNSW index              │
└──────────────────────────────────────────────────────────────┘
```

## 📚 Documentation

- [Feature README](docs/ai-search/README.md) - Detailed feature documentation
- [Integration Guide](docs/ai-search/INTEGRATION.md) - Step-by-step setup
- [Implementation Plan](docs/implementation-plan.md) - Original development plan

## 🧪 Running Tests

```bash
# Run all tests
pytest

# Run AI search tests only
pytest saleor/ai_search/tests/ -v

# With coverage
pytest --cov=saleor.ai_search
```

## 📝 License

BSD-3-Clause (same as Saleor)

---

# saleor-proto