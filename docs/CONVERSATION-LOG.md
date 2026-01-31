# AI Search POC Development Conversation Log

**Date**: January 30, 2026  
**Project**: AI-Powered Product Search & Recommendations for Saleor  
**Repository**: bobjac/saleor-proto

---

## Conversation Summary

This document captures the development process of the AI Search POC, built through an interactive conversation with GitHub Copilot (Claude Opus 4.5).

---

## Phase 1: Planning

### User Request
> Follow the instructions in `gen-poc-plan.prompt.md` to generate a PoC plan for an AI-powered search feature.

The prompt referenced a feature specification from a GitHub gist URL and a `constitution.md` file that contained Saleor codebase patterns.

### Result
Created comprehensive implementation plan at `docs/implementation-plan.md` with 14 sections covering:
1. Executive Summary
2. Architecture Overview
3. Data Models (5 Django models)
4. Plugin System for AI providers
5. Business Logic Services
6. GraphQL API Design
7. Background Tasks (Celery)
8. Infrastructure (Azure Bicep)
9. Testing Strategy
10. File Structure
11. Dependencies
12. Configuration
13. Rollout Plan
14. Success Metrics

---

## Phase 2: Implementation

### User Request
> Build the POC according to the implementation plan located at docs/implementation-plan.md

### Implementation Progress

#### Phase 1: Project Setup ✅
Created core app structure:
- `saleor/ai_search/__init__.py` - Configuration constants
- `saleor/ai_search/apps.py` - Django app configuration
- `saleor/ai_search/error_codes.py` - GraphQL error codes
- `saleor/ai_search/utils/text.py` - Text processing utilities
- `saleor/ai_search/utils/vector.py` - Vector math utilities

#### Phase 2: Data Layer ✅
Created 5 Django models:
- `ProductEmbedding` - Stores vector embeddings with pgvector
- `UserSearchPreference` - User personalization settings
- `SearchQuery` - Search history and analytics
- `ProductCoOccurrence` - Frequently bought together data
- `EmbeddingJob` - Background job tracking

Plus custom managers in `managers.py`.

#### Phase 3: Business Logic ✅
Created plugin architecture and services:
- `plugins/base.py` - Abstract plugin interface
- `plugins/azure_openai.py` - Azure OpenAI implementation
- `plugins/openai.py` - OpenAI implementation
- `embeddings.py` - Embedding generation service
- `search.py` - Main AI search orchestration
- `recommendations.py` - Similar products, frequently bought together
- `intent.py` - Natural language intent parsing

#### Phase 4: API Layer ✅
Created GraphQL schema:
- `graphql/ai_search/enums.py` - GraphQL enums
- `graphql/ai_search/types/` - Search results, recommendations, preferences types
- `graphql/ai_search/mutations/` - Update preferences, regenerate embedding
- `graphql/ai_search/resolvers.py` - Query resolvers
- `graphql/ai_search/dataloaders/` - Batched data loading
- `graphql/ai_search/schema.py` - Main schema definitions

#### Phase 5: Background Tasks ✅
Created Celery tasks:
- `tasks.py` - Embedding generation, co-occurrence updates
- `signals.py` - Auto-embedding on product changes

#### Phase 6: Infrastructure ✅
Created Azure Bicep templates:
- `infra/main.bicep` - Main orchestration
- `infra/modules/azure-openai.bicep` - Azure OpenAI with models
- `infra/modules/postgres.bicep` - PostgreSQL with pgvector
- `infra/modules/redis.bicep` - Redis Cache
- `infra/modules/key-vault.bicep` - Secret management
- `infra/modules/container-apps.bicep` - Container Apps hosting

#### Phase 7: Tests & Documentation ✅
Created:
- `saleor/ai_search/tests/` - Full test suite
- `docs/ai-search/README.md` - Feature documentation
- `docs/ai-search/INTEGRATION.md` - Integration guide

---

## Phase 3: Standalone POC Setup

### User Request
> How would I be able to run this POC locally? One of the prerequisites says "Saleor 3.x or later". The constitution file that generated the plan was generated from the Saleor source code repo which I don't have. That functionality needs to be stubbed out as part of the POC to run the ai_search feature.

### Solution
Created stub implementations of Saleor dependencies to run standalone:

#### Stub Models
- `saleor/product/models.py` - Product, Category, ProductType, ProductVariant
- `saleor/account/models.py` - User model
- `saleor/channel/models.py` - Channel model
- `saleor/core/permissions.py` - Permission enums

#### Stub GraphQL
- `saleor/graphql/core/mutations.py` - BaseMutation, ModelMutation
- `saleor/graphql/core/types.py` - ModelObjectType, CountableConnection
- `saleor/graphql/core/dataloaders.py` - DataLoader base
- `saleor/graphql/product/types.py` - ProductType GraphQL type
- `saleor/graphql/product/filters.py` - ProductFilterInput
- `saleor/graphql/account/types.py` - UserType
- `saleor/graphql/schema.py` - Main schema with AI Search integrated

#### Configuration
- `saleor/settings.py` - Django settings
- `saleor/urls.py` - URL configuration
- `saleor/celeryconf.py` - Celery configuration

#### Infrastructure
- `docker-compose.yml` - PostgreSQL+pgvector, Redis, API, Celery
- `Dockerfile` - Python container
- `requirements.txt` - All dependencies
- `.env.example` - Environment template

#### Sample Data
- `scripts/seed_data.py` - Creates products, categories, users
- `scripts/init-db.sql` - PostgreSQL initialization with pgvector

---

## Phase 4: Documentation

### User Request
> Create an instructions document locally on how to run this locally. Create a separate document on how to deploy to Azure and run it there. Put both documents in the /docs directory.

### Created Documents
1. `docs/LOCAL-SETUP.md` - Complete local development guide
2. `docs/AZURE-DEPLOYMENT.md` - Azure deployment guide with Bicep

---

## Files Created (Complete List)

### AI Search Module (`saleor/ai_search/`)
```
__init__.py
apps.py
error_codes.py
models.py
managers.py
embeddings.py
search.py
recommendations.py
intent.py
tasks.py
signals.py
utils/__init__.py
utils/text.py
utils/vector.py
plugins/__init__.py
plugins/base.py
plugins/azure_openai.py
plugins/openai.py
tests/__init__.py
tests/conftest.py
tests/test_models.py
tests/test_search.py
tests/test_embeddings.py
tests/test_recommendations.py
tests/test_graphql.py
tests/test_tasks.py
```

### GraphQL (`saleor/graphql/ai_search/`)
```
__init__.py
enums.py
schema.py
resolvers.py
types/__init__.py
types/search.py
types/recommendations.py
types/preferences.py
mutations/__init__.py
mutations/preferences.py
mutations/embedding.py
dataloaders/__init__.py
dataloaders/embeddings.py
dataloaders/recommendations.py
```

### Stub Modules
```
saleor/__init__.py
saleor/settings.py
saleor/urls.py
saleor/wsgi.py
saleor/celeryconf.py
saleor/product/__init__.py
saleor/product/models.py
saleor/account/__init__.py
saleor/account/models.py
saleor/channel/__init__.py
saleor/channel/models.py
saleor/core/__init__.py
saleor/core/permissions.py
saleor/graphql/__init__.py
saleor/graphql/schema.py
saleor/graphql/core/__init__.py
saleor/graphql/core/mutations.py
saleor/graphql/core/types.py
saleor/graphql/core/dataloaders.py
saleor/graphql/core/enums.py
saleor/graphql/product/__init__.py
saleor/graphql/product/types.py
saleor/graphql/product/filters.py
saleor/graphql/account/__init__.py
saleor/graphql/account/types.py
saleor/graphql/tests/__init__.py
saleor/graphql/tests/utils.py
```

### Infrastructure (`infra/`)
```
main.bicep
parameters.dev.json
parameters.prod.json
modules/azure-openai.bicep
modules/postgres.bicep
modules/redis.bicep
modules/key-vault.bicep
modules/container-apps.bicep
```

### Root Files
```
manage.py
requirements.txt
Dockerfile
docker-compose.yml
pytest.ini
.env.example
README.md
```

### Documentation (`docs/`)
```
implementation-plan.md
LOCAL-SETUP.md
AZURE-DEPLOYMENT.md
ai-search/README.md
ai-search/INTEGRATION.md
```

### Scripts (`scripts/`)
```
init-db.sql
seed_data.py
```

---

## Key Technical Decisions

1. **Plugin Architecture**: Used abstract base class pattern for AI providers to support both Azure OpenAI and OpenAI with same interface.

2. **pgvector for Embeddings**: Chose PostgreSQL with pgvector extension for vector similarity search instead of dedicated vector database to minimize infrastructure complexity.

3. **Graceful Fallback**: Implemented fallback to PostgreSQL full-text search when AI confidence is low or provider is unavailable.

4. **Background Processing**: Used Celery for embedding generation to avoid blocking API requests.

5. **Stub Dependencies**: Created minimal Saleor model stubs to enable standalone POC without full Saleor installation.

6. **GraphQL Following Saleor Patterns**: Maintained Saleor's GraphQL conventions (connections, mutations with errors, etc.) for easier future integration.

---

## How to Run

### Quick Start (Docker)
```bash
cp .env.example .env
# Edit .env with your AI credentials

docker-compose up -d
docker-compose exec api python manage.py migrate
docker-compose exec api python scripts/seed_data.py

open http://localhost:8000/graphql/
```

### Test Query
```graphql
query {
  aiSearch(
    query: "comfortable running shoes"
    channel: "default-channel"
    first: 5
  ) {
    edges {
      node {
        product { name }
        relevanceScore
      }
    }
    usedFallback
  }
}
```

---

## Next Steps for Production

1. Integrate with actual Saleor codebase (remove stubs)
2. Add comprehensive error handling
3. Implement caching layer
4. Add rate limiting
5. Set up monitoring and alerting
6. Performance testing with realistic data volumes
7. Security review
