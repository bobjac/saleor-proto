# Running the AI Search POC Locally

This guide walks you through running the AI-Powered Product Search & Recommendations POC on your local machine.

## Prerequisites

- **Docker Desktop** (recommended) - for PostgreSQL and Redis
- **Python 3.12+** - for running the Django application
- **AI Provider Access** - Azure OpenAI or OpenAI API key

## Option 1: Full Docker Setup (Easiest)

This runs everything in containers - no local Python setup required.

### Step 1: Clone and Configure

```bash
cd /Users/bobjacobs/work/src/github.com/bobjac/saleor-proto

# Copy environment template
cp .env.example .env
```

### Step 2: Add Your AI Credentials

Edit `.env` with your preferred editor:

**For Azure OpenAI:**
```bash
AI_SEARCH_PROVIDER=azure_openai
AZURE_OPENAI_ENDPOINT=https://your-instance.openai.azure.com/
AZURE_OPENAI_API_KEY=your-api-key-here
AI_SEARCH_EMBEDDING_MODEL=text-embedding-3-large
AI_SEARCH_CHAT_MODEL=gpt-4o
```

**For OpenAI:**
```bash
AI_SEARCH_PROVIDER=openai
OPENAI_API_KEY=sk-your-api-key-here
AI_SEARCH_EMBEDDING_MODEL=text-embedding-3-large
AI_SEARCH_CHAT_MODEL=gpt-4o
```

### Step 3: Start All Services

```bash
# Start PostgreSQL, Redis, API, and Celery worker
docker-compose up -d

# Wait for services to be healthy (about 30 seconds)
docker-compose ps
```

### Step 4: Initialize the Database

```bash
# Run Django migrations
docker-compose exec api python manage.py migrate

# Load sample data (products, categories, users)
docker-compose exec api python scripts/seed_data.py
```

### Step 5: Access the Application

- **GraphQL Playground**: http://localhost:8000/graphql/
- **Django Admin**: http://localhost:8000/admin/ (login: admin@example.com / admin123)

### Step 6: View Logs

```bash
# All services
docker-compose logs -f

# Just the API
docker-compose logs -f api

# Just the Celery worker (for embedding generation)
docker-compose logs -f celery
```

### Stopping the Services

```bash
# Stop all services
docker-compose down

# Stop and remove all data (fresh start)
docker-compose down -v
```

---

## Option 2: Local Python Development

This setup gives you more control and faster iteration during development.

### Step 1: Start Infrastructure Only

```bash
# Start just PostgreSQL with pgvector and Redis
docker-compose up -d db redis

# Verify they're running
docker-compose ps
```

### Step 2: Create Python Virtual Environment

```bash
cd /Users/bobjacobs/work/src/github.com/bobjac/saleor-proto

# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Step 3: Configure Environment

```bash
# Copy template
cp .env.example .env

# Edit with your AI credentials (see Option 1, Step 2 above)
```

### Step 4: Load Environment Variables

```bash
# Load all variables from .env
export $(grep -v '^#' .env | xargs)

# Or source it (if using dotenv)
source .env
```

### Step 5: Initialize Database

```bash
# Run migrations to create tables
python manage.py migrate

# Load sample data
python scripts/seed_data.py
```

### Step 6: Start the Django Server

**Terminal 1 - API Server:**
```bash
source venv/bin/activate
export $(grep -v '^#' .env | xargs)
python manage.py runserver
```

**Terminal 2 - Celery Worker (for background tasks):**
```bash
source venv/bin/activate
export $(grep -v '^#' .env | xargs)
celery -A saleor.celeryconf worker -Q ai-search -l info
```

### Step 7: Access the Application

- **GraphQL Playground**: http://localhost:8000/graphql/

---

## Testing the AI Search

### 1. List Products (Verify Data Loaded)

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

### 2. Basic AI Search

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
    totalCount
    parsedIntent {
      keywords
      intent
      confidence
    }
    usedFallback
  }
}
```

### 3. Search with Explanations

```graphql
query {
  aiSearch(
    query: "warm jacket for winter"
    channel: "default-channel"
    first: 3
    includeExplanations: true
  ) {
    edges {
      node {
        product {
          name
        }
        relevanceScore
        explanation {
          summary
          matchedAttributes
        }
      }
    }
  }
}
```

### 4. Natural Language Queries to Try

- "red cotton t-shirt for summer"
- "electronics under $500"
- "yoga equipment for beginners"
- "formal dress for evening event"
- "noise canceling headphones for work"

---

## Generating Product Embeddings

Embeddings are generated automatically when products are created (via Django signals). To manually generate embeddings for existing products:

### Via Django Shell

```bash
# If using Docker
docker-compose exec api python manage.py shell

# If running locally
python manage.py shell
```

```python
from saleor.ai_search.tasks import batch_generate_embeddings_task
from saleor.product.models import Product
from saleor.channel.models import Channel

channel = Channel.objects.get(slug='default-channel')
product_ids = list(Product.objects.values_list('id', flat=True))

# Queue embedding generation (runs in Celery)
batch_generate_embeddings_task.delay(product_ids, channel.id)
print(f"Queued embedding generation for {len(product_ids)} products")
```

### Check Embedding Status

```python
from saleor.ai_search.models import ProductEmbedding

# Count embeddings
print(f"Total embeddings: {ProductEmbedding.objects.count()}")

# See which products have embeddings
for emb in ProductEmbedding.objects.all()[:5]:
    print(f"  - {emb.product.name}: {len(emb.embedding)} dimensions")
```

---

## Troubleshooting

### "Connection refused" to PostgreSQL

```bash
# Check if PostgreSQL is running
docker-compose ps db

# Check logs
docker-compose logs db

# Restart if needed
docker-compose restart db
```

### "Connection refused" to Redis

```bash
# Check if Redis is running
docker-compose ps redis

# Test connection
docker-compose exec redis redis-cli ping
# Should return: PONG
```

### Celery tasks not running

```bash
# Check if worker is running
docker-compose ps celery

# Check worker logs
docker-compose logs -f celery

# Verify queue connection
docker-compose exec celery celery -A saleor.celeryconf inspect active
```

### AI Search returns no results

1. **Check embeddings exist:**
   ```python
   from saleor.ai_search.models import ProductEmbedding
   print(ProductEmbedding.objects.count())
   ```

2. **Check AI provider credentials:**
   ```bash
   echo $AZURE_OPENAI_API_KEY  # Should show your key
   echo $AZURE_OPENAI_ENDPOINT # Should show your endpoint
   ```

3. **Check Celery logs for errors:**
   ```bash
   docker-compose logs celery | grep -i error
   ```

### Migration errors

```bash
# Reset and recreate database
docker-compose down -v
docker-compose up -d db redis
docker-compose exec api python manage.py migrate
docker-compose exec api python scripts/seed_data.py
```

---

## Running Tests

```bash
# If using Docker
docker-compose exec api pytest saleor/ai_search/tests/ -v

# If running locally
pytest saleor/ai_search/tests/ -v

# With coverage
pytest --cov=saleor.ai_search saleor/ai_search/tests/
```

---

## Development Tips

### Hot Reload

The Django development server automatically reloads when you change Python files. If using Docker:

```bash
# Code changes are reflected immediately due to volume mount
docker-compose logs -f api
```

### Database Shell

```bash
# Connect to PostgreSQL
docker-compose exec db psql -U saleor -d saleor_ai_search

# Check tables
\dt

# Check embeddings
SELECT product_id, embedding_model, created_at FROM ai_search_productembedding;
```

### Clear All Data

```bash
# Remove all Docker volumes (fresh database)
docker-compose down -v

# Recreate
docker-compose up -d
docker-compose exec api python manage.py migrate
docker-compose exec api python scripts/seed_data.py
```
