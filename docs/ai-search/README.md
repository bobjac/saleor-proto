# AI-Powered Product Search & Recommendations

This module adds AI-powered semantic search and personalized recommendations to Saleor.

## Features

- **Natural Language Search**: Understand customer intent from conversational queries
- **Semantic Similarity**: Find products based on meaning, not just keywords
- **Personalized Recommendations**: Tailored suggestions based on user behavior
- **Frequently Bought Together**: Co-purchase patterns for upselling
- **Similar Products**: Alternative options based on vector similarity
- **Graceful Fallback**: Automatic fallback to PostgreSQL full-text search

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                      GraphQL API                              │
├──────────────────────────────────────────────────────────────┤
│  aiSearch()    similarProducts()    personalizedRecommendations() │
└──────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────┐
│                    Business Logic                             │
├──────────────────────────────────────────────────────────────┤
│  AISearchService  │  RecommendationEngine  │  EmbeddingService │
└──────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────┐
│                     Plugin Layer                              │
├──────────────────────────────────────────────────────────────┤
│         AzureOpenAIPlugin    │    OpenAIPlugin               │
└──────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────┐
│                    Data Layer                                 │
├──────────────────────────────────────────────────────────────┤
│  ProductEmbedding  │  ProductCoOccurrence  │  SearchQuery    │
└──────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────┐
│              PostgreSQL + pgvector                            │
└──────────────────────────────────────────────────────────────┘
```

## Configuration

### Environment Variables

```bash
# AI Provider Selection
AI_SEARCH_PROVIDER=azure_openai  # or 'openai'

# Azure OpenAI Configuration
AZURE_OPENAI_ENDPOINT=https://your-instance.openai.azure.com/
AZURE_OPENAI_API_KEY=your-api-key
AI_SEARCH_EMBEDDING_MODEL=text-embedding-3-large
AI_SEARCH_CHAT_MODEL=gpt-4o

# OpenAI Configuration (alternative)
OPENAI_API_KEY=sk-your-api-key

# Behavior
AI_SEARCH_FALLBACK_THRESHOLD=0.5
AI_SEARCH_CACHE_TTL_SECONDS=3600
```

### Django Settings

```python
# settings.py
INSTALLED_APPS = [
    ...
    "saleor.ai_search",
]

# AI Search settings
AI_SEARCH = {
    "EMBEDDING_DIMENSIONS": 1536,
    "BATCH_SIZE": 50,
    "MAX_QUERY_LENGTH": 500,
    "FALLBACK_THRESHOLD": 0.5,
}
```

## Usage

### GraphQL Queries

#### AI Search
```graphql
query {
  aiSearch(
    query: "comfortable running shoes for beginners"
    channel: "default-channel"
    first: 20
    minRelevance: 0.6
    includeExplanations: true
  ) {
    edges {
      node {
        product {
          id
          name
        }
        relevanceScore
        explanation {
          summary
          matchedAttributes
        }
      }
    }
    parsedIntent {
      keywords
      intent
      confidence
    }
    usedFallback
  }
}
```

#### Similar Products
```graphql
query {
  product(id: "UHJvZHVjdDox", channel: "default-channel") {
    similarProducts(channel: "default-channel", first: 6) {
      edges {
        node {
          id
          name
          thumbnail { url }
        }
      }
    }
  }
}
```

#### Frequently Bought Together
```graphql
query {
  product(id: "UHJvZHVjdDox", channel: "default-channel") {
    frequentlyBoughtTogether(channel: "default-channel", first: 4) {
      edges {
        node {
          product {
            id
            name
          }
          confidenceScore
        }
      }
    }
  }
}
```

### Mutations

#### Update Search Preferences
```graphql
mutation {
  accountUpdateSearchPreferences(input: {
    enablePersonalization: true
    enableHistory: true
    preferredCategories: ["clothing", "shoes"]
  }) {
    searchPreference {
      enablePersonalization
    }
    errors {
      message
    }
  }
}
```

## Embedding Management

### Automatic Generation

Embeddings are automatically generated via Django signals when:
- A new product is created
- A product's name, description, or attributes change

### Manual Regeneration

```bash
# Regenerate all embeddings for a channel
python manage.py regenerate_embeddings --channel=default-channel

# Regenerate for specific products
python manage.py regenerate_embeddings --product-ids=1,2,3
```

### Celery Tasks

```python
from saleor.ai_search.tasks import (
    generate_product_embedding_task,
    batch_generate_embeddings_task,
)

# Single product
generate_product_embedding_task.delay(product_id=123, channel_id=1)

# Batch
batch_generate_embeddings_task.delay(
    product_ids=[1, 2, 3, 4, 5],
    channel_id=1,
)
```

## Performance

### Caching

- Search results cached for 1 hour (configurable)
- Embeddings stored in PostgreSQL with pgvector
- Co-occurrence data incrementally updated

### Scaling

- Embedding generation runs in background (Celery)
- Vector search uses pgvector's HNSW index
- Supports batch processing for bulk updates

## Monitoring

### Metrics to Track

1. **Search Quality**
   - AI confidence scores
   - Fallback rate
   - Click-through rate on results

2. **Performance**
   - Embedding generation latency
   - Search query latency
   - Cache hit rate

3. **Costs**
   - API calls to Azure OpenAI / OpenAI
   - Token usage

### Logging

```python
import logging
logger = logging.getLogger("saleor.ai_search")

# Logs include:
# - Search queries and intents
# - Embedding generation events
# - Fallback triggers
# - API errors
```

## Testing

```bash
# Run all AI search tests
pytest saleor/ai_search/tests/ -v

# Run specific test file
pytest saleor/ai_search/tests/test_search.py -v

# With coverage
pytest saleor/ai_search/tests/ --cov=saleor.ai_search
```

## Troubleshooting

### Common Issues

1. **"No AI plugin available"**
   - Check `AI_SEARCH_PROVIDER` environment variable
   - Verify API keys are set correctly

2. **Low search relevance**
   - Ensure embeddings are up to date
   - Check `AI_SEARCH_FALLBACK_THRESHOLD` setting

3. **Slow embedding generation**
   - Verify Celery workers are running
   - Check API rate limits

### Debug Mode

```python
# Enable debug logging
LOGGING = {
    'loggers': {
        'saleor.ai_search': {
            'level': 'DEBUG',
        },
    },
}
```

## License

Same as Saleor - BSD-3-Clause
