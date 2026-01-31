# Implementation Plan: AI-Powered Product Search & Recommendations

> **Generated:** January 30, 2026
> **Feature Spec:** https://github.com/bobjac/featurestash/blob/main/saleor/ai-product-search-recommendations.md
> **Constitution:** constitution.md
> **Status:** PENDING REVIEW

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Feature Requirements](#2-feature-requirements)
3. [Constitution Alignment](#3-constitution-alignment)
4. [Technical Architecture](#4-technical-architecture)
5. [Data Model](#5-data-model)
6. [API Design](#6-api-design)
7. [UI Components](#7-ui-components)
8. [Azure Infrastructure](#8-azure-infrastructure)
9. [Implementation Phases](#9-implementation-phases)
10. [File Structure](#10-file-structure)
11. [Testing Strategy](#11-testing-strategy)
12. [Documentation Deliverables](#12-documentation-deliverables)
13. [Risks & Mitigations](#13-risks--mitigations)
14. [Approval Checklist](#14-approval-checklist)

---

## 1. Executive Summary

### Feature Overview

This feature transforms the Saleor e-commerce search experience by enabling natural language product queries and AI-powered personalized recommendations. Customers can describe products in conversational terms (e.g., "flowy dress for outdoor summer wedding") instead of relying on exact keywords, while receiving intelligent recommendations based on their browsing history, purchase patterns, and stated preferences.

### Business Value

- **Increased Conversion**: Reduce time-to-purchase by enabling customers to find relevant products faster
- **Higher AOV**: Personalized recommendations drive cross-sell and upsell opportunities
- **Reduced Bounce Rate**: Zero-result searches decrease dramatically with semantic understanding
- **Customer Satisfaction**: Natural language search meets modern customer expectations
- **Competitive Advantage**: AI-powered commerce differentiates from basic e-commerce platforms

### Scope

**In Scope:**
- [ ] Natural language search query processing via AI
- [ ] Semantic product matching and ranking
- [ ] Product embedding generation and vector storage
- [ ] Personalized recommendation engine
- [ ] "Frequently Bought Together" recommendations
- [ ] "Similar Products" recommendations
- [ ] Search result explanations ("Why we picked these")
- [ ] Progressive search refinement
- [ ] GraphQL API for all search/recommendation features
- [ ] Celery tasks for background embedding generation
- [ ] Plugin architecture for AI provider abstraction

**Out of Scope (Phase 2+):**
- [ ] Voice search integration
- [ ] Visual/image-based search
- [ ] AR "see it in your space" features
- [ ] Social shopping features
- [ ] Proactive push notifications
- [ ] Real-time chat assistant

### Key Deliverables

- [ ] AI Search Plugin (provider-agnostic)
- [ ] Product Embedding Service
- [ ] Recommendation Engine
- [ ] GraphQL Schema Extensions
- [ ] Search Analytics Dashboard (basic)
- [ ] Migration-compatible Django models
- [ ] Comprehensive test suite
- [ ] Integration documentation

---

## 2. Feature Requirements

### 2.1 Functional Requirements

| ID | Requirement | Priority | Source |
|----|-------------|----------|--------|
| FR-001 | System shall accept natural language search queries up to 500 characters | P0 | Workflow 1 |
| FR-002 | System shall return semantically relevant products even without exact keyword matches | P0 | Experience Principle 1 |
| FR-003 | System shall rank search results by relevance score | P0 | Workflow 1 |
| FR-004 | System shall provide "Why we picked these" explanations for top results | P1 | Experience Principle 2 |
| FR-005 | System shall support search refinement via follow-up queries | P1 | Experience Principle 3 |
| FR-006 | System shall generate product embeddings for semantic search | P0 | Technical |
| FR-007 | System shall provide "Frequently Bought Together" recommendations | P0 | Recommendation Scenarios |
| FR-008 | System shall provide "Similar Products" recommendations | P0 | Workflow 2 |
| FR-009 | System shall provide personalized recommendations based on user history | P1 | Workflow 5 |
| FR-010 | System shall support gift finder mode with guided questions | P2 | Workflow 3 |
| FR-011 | System shall extract and match product requirements from queries | P1 | Workflow 4 |
| FR-012 | System shall fall back to traditional search when AI confidence is low | P0 | Experience Principle 5 |
| FR-013 | System shall respect channel-specific product visibility | P0 | Constitution |
| FR-014 | System shall support multiple AI provider backends (Azure OpenAI, OpenAI, etc.) | P1 | Technical |
| FR-015 | System shall batch process embedding generation asynchronously | P0 | Constitution Pattern |

### 2.2 Non-Functional Requirements

| ID | Requirement | Priority | Source |
|----|-------------|----------|--------|
| NFR-001 | Search query latency < 500ms p95 (excluding AI provider latency) | P0 | UX |
| NFR-002 | Embedding generation shall not block product creation | P0 | Constitution |
| NFR-003 | System shall handle 100+ concurrent search requests | P1 | Scalability |
| NFR-004 | AI provider failures shall gracefully degrade to traditional search | P0 | Experience Principle 5 |
| NFR-005 | User preference data shall be encryptable in private_metadata | P1 | Privacy |
| NFR-006 | System shall be compatible with PostgreSQL 12+ | P0 | Constitution |
| NFR-007 | All new code shall have >80% test coverage | P0 | Constitution |
| NFR-008 | System shall support horizontal scaling via stateless design | P1 | Technical |

### 2.3 Acceptance Criteria

- [ ] Natural language query "comfortable shoes for standing all day" returns relevant footwear products
- [ ] Search results include relevance scores visible in API response
- [ ] Products without embeddings are excluded from AI search but included in fallback
- [ ] "Similar Products" returns products with >70% semantic similarity
- [ ] "Frequently Bought Together" based on actual order history
- [ ] Personalized recommendations differ between users with different purchase histories
- [ ] AI provider can be swapped via plugin configuration without code changes
- [ ] All GraphQL queries respect existing permission model
- [ ] Search works correctly with channel parameter
- [ ] Background tasks use Celery with proper queue configuration

### 2.4 User Stories

| ID | As a... | I want to... | So that... |
|----|---------|--------------|------------|
| US-001 | Customer | Search using natural language | I can find products without knowing exact names |
| US-002 | Customer | See why products were recommended | I can trust the search results |
| US-003 | Customer | Refine my search conversationally | I don't have to start over with new keywords |
| US-004 | Customer | Get personalized recommendations | I discover products I actually want |
| US-005 | Gift Buyer | Describe the recipient and occasion | I get suitable gift suggestions |
| US-006 | Admin | Configure AI provider settings | I can choose my AI service |
| US-007 | Admin | Monitor search analytics | I can optimize the search experience |
| US-008 | Developer | Extend search with custom providers | I can integrate proprietary AI services |

---

## 3. Constitution Alignment

### 3.1 Technology Stack Comparison

| Component | Constitution Requirement | Implementation Choice |
|-----------|-------------------------|----------------------|
| Language | Python 3.12.x | Python 3.12.x ✓ |
| Framework | Django 5.2.x | Django 5.2.x ✓ |
| API | Graphene <3.0 | Graphene <3.0 ✓ |
| Task Queue | Celery >=4.4.5,<6.0 | Celery >=4.4.5,<6.0 ✓ |
| Database | PostgreSQL 12+ with pgvector | PostgreSQL 12+ ✓ (pgvector extension) |
| Cache | Redis 5.x | Redis 5.x ✓ |
| Testing | pytest >=8.3.2 | pytest >=8.3.2 ✓ |

### 3.2 Patterns to Follow

| Pattern | Constitution Section | Application |
|---------|---------------------|-------------|
| Search Function Signature | 14.1 | Implement `ai_search_products(qs, value, user_context)` |
| DataLoader Pattern | 14.2 | Create `ProductEmbeddingLoader`, `RecommendationLoader` |
| Celery Task Interface | 14.3 | Use `@app.task` for embedding generation |
| GraphQL Resolver Interface | 14.4 | Follow `resolve_*` patterns with `ResolveInfo` |
| Plugin Method Interface | 14.5 | Extend `BasePlugin` for AI provider abstraction |
| Error Handling | 8.4 | Create `AISearchErrorCode` enum |
| Logging | 8.5 | Use `logging.getLogger(__name__)` and `get_task_logger` |

### 3.3 Interfaces to Implement

| Interface | Section | Purpose |
|-----------|---------|---------|
| `search_products(qs, value)` | 14.1 | Extend with AI-enhanced variant |
| `BaseDataLoader` | 14.2 | Product embeddings, recommendations |
| `@app.task` | 14.3 | Embedding generation, model updates |
| `BasePlugin` | 17.5 | AI provider abstraction |

### 3.4 Base Classes to Extend

| Base Class | Section | New Class |
|------------|---------|-----------|
| `ModelWithMetadata` | 17.1 | `ProductEmbedding`, `UserSearchPreference` |
| `BasePlugin` | 17.5 | `AISearchPlugin`, `OpenAISearchPlugin`, `AzureOpenAISearchPlugin` |
| `SortableModel` | 17.2 | Not needed for this feature |
| `PublishableModel` | 17.3 | Not needed for this feature |

### 3.5 Enums to Use

| Enum | Section | Usage |
|------|---------|-------|
| `ProductErrorCode` | 15.1 | Extend or reuse for search errors |
| `JobStatus` | 15.8 | For embedding generation job tracking |
| `ProductPermissions` | 15.9 | Access control for search admin |

### 3.6 Models to Match

| Existing Model | Section | Relationship |
|----------------|---------|--------------|
| `Product` | 16.1 | OneToOne with `ProductEmbedding` |
| `ProductVariant` | 16.2 | Include variant data in embeddings |
| `Category` | 16.3 | Include category context in embeddings |
| `User` | 16.5 | OneToOne with `UserSearchPreference` |
| `Order` | 16.6 | Read for "Frequently Bought Together" |
| `OrderLine` | 16.7 | Analyze purchase patterns |
| `Attribute` | 16.8 | Include in product embedding text |
| `AttributeValue` | 16.9 | Include in product embedding text |

---

## 4. Technical Architecture

### 4.1 Architecture Overview

The AI-Powered Search & Recommendations feature follows a **layered architecture** that integrates with Saleor's existing modular monolith pattern. The system uses a **plugin-based design** for AI provider abstraction, allowing customers to use Azure OpenAI, OpenAI, or custom providers.

```
┌─────────────────────────────────────────────────────────────────┐
│                        GraphQL API Layer                         │
│  ┌─────────────┐  ┌──────────────────┐  ┌────────────────────┐  │
│  │ AI Search   │  │ Recommendations  │  │ Search Analytics   │  │
│  │ Queries     │  │ Queries          │  │ Queries            │  │
│  └─────────────┘  └──────────────────┘  └────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Business Logic Layer                        │
│  ┌─────────────────┐  ┌───────────────────┐  ┌───────────────┐  │
│  │ AI Search       │  │ Recommendation    │  │ Embedding     │  │
│  │ Service         │  │ Engine            │  │ Service       │  │
│  └─────────────────┘  └───────────────────┘  └───────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                       Plugin Layer                               │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │                    AISearchPlugin (Abstract)                 ││
│  │  ┌────────────────┐  ┌────────────────┐  ┌───────────────┐  ││
│  │  │ Azure OpenAI   │  │ OpenAI         │  │ Custom        │  ││
│  │  │ Provider       │  │ Provider       │  │ Provider      │  ││
│  │  └────────────────┘  └────────────────┘  └───────────────┘  ││
│  └─────────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                        Data Layer                                │
│  ┌──────────────┐  ┌──────────────┐  ┌───────────────────────┐  │
│  │ PostgreSQL   │  │ Redis        │  │ External AI Service   │  │
│  │ + pgvector   │  │ Cache        │  │ (Azure OpenAI/OpenAI) │  │
│  └──────────────┘  └──────────────┘  └───────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Background Tasks (Celery)                    │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐  │
│  │ Generate        │  │ Update          │  │ Compute         │  │
│  │ Embeddings      │  │ Recommendations │  │ Co-purchase     │  │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

### 4.2 Component Diagram

```
                    ┌─────────────────┐
                    │   Storefront    │
                    │   (Client)      │
                    └────────┬────────┘
                             │ GraphQL
                             ▼
┌────────────────────────────────────────────────────────────┐
│                     Saleor Backend                          │
│  ┌──────────────────────────────────────────────────────┐  │
│  │                 graphql/ai_search/                    │  │
│  │  ┌────────────┐  ┌─────────────┐  ┌──────────────┐   │  │
│  │  │ schema.py  │  │ types/      │  │ mutations/   │   │  │
│  │  │            │  │             │  │              │   │  │
│  │  │ - aiSearch │  │ - AISearch  │  │ - UpdatePref │   │  │
│  │  │ - recommend│  │   Result    │  │              │   │  │
│  │  └────────────┘  └─────────────┘  └──────────────┘   │  │
│  └──────────────────────────────────────────────────────┘  │
│                            │                                │
│                            ▼                                │
│  ┌──────────────────────────────────────────────────────┐  │
│  │                   ai_search/                          │  │
│  │  ┌────────────┐  ┌─────────────┐  ┌──────────────┐   │  │
│  │  │ search.py  │  │ recommend.py│  │ embeddings.py│   │  │
│  │  │            │  │             │  │              │   │  │
│  │  │ - ai_search│  │ - similar   │  │ - generate   │   │  │
│  │  │ - fallback │  │ - bought    │  │ - store      │   │  │
│  │  │            │  │ - personal  │  │ - retrieve   │   │  │
│  │  └────────────┘  └─────────────┘  └──────────────┘   │  │
│  │                                                       │  │
│  │  ┌────────────┐  ┌─────────────┐  ┌──────────────┐   │  │
│  │  │ models.py  │  │ tasks.py    │  │ plugin.py    │   │  │
│  │  │            │  │             │  │              │   │  │
│  │  │ - Product  │  │ - generate_ │  │ - BaseAI     │   │  │
│  │  │   Embedding│  │   embedding │  │   Plugin     │   │  │
│  │  │ - UserPref │  │ - update_   │  │ - OpenAI     │   │  │
│  │  │            │  │   recommend │  │ - AzureOpenAI│   │  │
│  │  └────────────┘  └─────────────┘  └──────────────┘   │  │
│  └──────────────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────────────┘
         │                    │                    │
         ▼                    ▼                    ▼
┌──────────────┐    ┌─────────────────┐    ┌──────────────┐
│  PostgreSQL  │    │     Redis       │    │  AI Service  │
│  + pgvector  │    │  Cache/Broker   │    │ (Azure/OpenAI│
└──────────────┘    └─────────────────┘    └──────────────┘
```

### 4.3 Data Flow Diagram

**Search Flow:**
```
User Query ──▶ GraphQL ──▶ AI Search Service ──▶ Plugin (embed query)
                                   │                    │
                                   │                    ▼
                                   │              AI Provider
                                   │                    │
                                   │◀─── query embedding ◀─┘
                                   │
                                   ▼
                          Vector Similarity Search
                          (PostgreSQL pgvector)
                                   │
                                   ▼
                          Rank & Filter Results
                                   │
                                   ▼
                          Generate Explanations ──▶ Response
```

**Embedding Generation Flow:**
```
Product Create/Update ──▶ product_updated signal ──▶ Mark dirty
                                                         │
                                                         ▼
Celery Beat ──▶ generate_embeddings_task ──▶ Fetch dirty products
                                                         │
                                                         ▼
                                                 Build product text
                                                         │
                                                         ▼
                                                 Plugin (embed text)
                                                         │
                                                         ▼
                                                    AI Provider
                                                         │
                                                         ▼
                                                 Store in pgvector
                                                         │
                                                         ▼
                                                 Clear dirty flag
```

### 4.4 Key Components

| Component | Responsibility | Dependencies |
|-----------|---------------|--------------|
| `AISearchService` | Orchestrates AI-enhanced search | Plugin, EmbeddingService |
| `EmbeddingService` | Generates and manages embeddings | Plugin, PostgreSQL |
| `RecommendationEngine` | Computes all recommendation types | EmbeddingService, OrderData |
| `AISearchPlugin` | Abstract interface for AI providers | External AI API |
| `OpenAISearchPlugin` | OpenAI-specific implementation | OpenAI API |
| `AzureOpenAISearchPlugin` | Azure OpenAI implementation | Azure OpenAI API |
| `ProductEmbeddingLoader` | DataLoader for batch embedding retrieval | PostgreSQL |
| `CoPurchaseAnalyzer` | Analyzes order data for "bought together" | OrderLine model |

### 4.5 Integration Points

| Integration | Type | Purpose |
|-------------|------|---------|
| Existing Product Search | Extend | Fallback + hybrid search |
| Product Create/Update Signals | Hook | Trigger embedding generation |
| Celery Beat | Schedule | Periodic embedding updates |
| Plugin Manager | Register | AI provider plugins |
| GraphQL Schema | Extend | New queries and types |
| Redis Cache | Use | Cache popular search results, embeddings |
| Order Data | Read | Co-purchase analysis |

---

## 5. Data Model

### 5.1 Entities Table

| Entity | Purpose | Constitution Model Reference |
|--------|---------|------------------------------|
| `ProductEmbedding` | Store product vector embeddings | Extends Product (OneToOne) |
| `ProductEmbeddingJob` | Track embedding generation jobs | Uses JobStatus enum (15.8) |
| `UserSearchPreference` | Store user search preferences | Extends User (OneToOne) |
| `SearchQuery` | Log search queries for analytics | New entity |
| `ProductCoOccurrence` | Cache co-purchase relationships | Derived from OrderLine |

### 5.2 Entity Field Details

#### ProductEmbedding

```python
class ProductEmbedding(models.Model):
    """Stores vector embedding for a product."""
    
    # Primary relationship
    product = models.OneToOneField(
        "product.Product",
        on_delete=models.CASCADE,
        related_name="embedding",
        primary_key=True,
    )
    
    # Vector embedding (pgvector)
    embedding = VectorField(dimensions=1536)  # OpenAI ada-002 dimensions
    
    # Embedding metadata
    embedding_model = models.CharField(max_length=100)  # e.g., "text-embedding-ada-002"
    embedding_version = models.CharField(max_length=50)  # For tracking model updates
    
    # Source text used for embedding (for debugging/recomputation)
    source_text_hash = models.CharField(max_length=64)  # SHA256 of source text
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        app_label = "ai_search"
        indexes = [
            # pgvector index for similarity search
            IvfflatIndex(fields=["embedding"], lists=100, opclass="vector_cosine_ops"),
        ]
```

#### UserSearchPreference

```python
class UserSearchPreference(ModelWithMetadata):
    """Stores user preferences for personalized search."""
    
    user = models.OneToOneField(
        "account.User",
        on_delete=models.CASCADE,
        related_name="search_preference",
        primary_key=True,
    )
    
    # Preference data
    preferred_categories = models.JSONField(default=list)  # Category IDs
    preferred_brands = models.JSONField(default=list)  # Brand values from attributes
    size_preferences = models.JSONField(default=dict)  # {"clothing": "M", "shoes": "10"}
    price_range = models.JSONField(default=dict)  # {"min": 0, "max": null}
    
    # Behavioral signals
    style_embedding = VectorField(dimensions=1536, null=True)  # Computed from purchases
    
    # Privacy controls
    personalization_enabled = models.BooleanField(default=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        app_label = "ai_search"
```

#### SearchQuery

```python
class SearchQuery(models.Model):
    """Logs search queries for analytics."""
    
    id = models.UUIDField(primary_key=True, default=uuid4)
    
    # Query data
    query_text = models.TextField()
    query_embedding = VectorField(dimensions=1536, null=True)
    
    # Context
    user = models.ForeignKey(
        "account.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="search_queries",
    )
    channel = models.ForeignKey(
        "channel.Channel",
        on_delete=models.CASCADE,
        related_name="search_queries",
    )
    session_id = models.CharField(max_length=100, null=True, blank=True)
    
    # Results
    result_count = models.IntegerField()
    used_ai_search = models.BooleanField()
    fallback_used = models.BooleanField(default=False)
    
    # Engagement
    clicked_product_ids = models.JSONField(default=list)
    purchased_product_ids = models.JSONField(default=list)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        app_label = "ai_search"
        indexes = [
            models.Index(fields=["channel", "created_at"]),
            models.Index(fields=["user", "created_at"]),
        ]
```

#### ProductCoOccurrence

```python
class ProductCoOccurrence(models.Model):
    """Caches co-purchase relationships between products."""
    
    product_a = models.ForeignKey(
        "product.Product",
        on_delete=models.CASCADE,
        related_name="co_occurrences_as_a",
    )
    product_b = models.ForeignKey(
        "product.Product",
        on_delete=models.CASCADE,
        related_name="co_occurrences_as_b",
    )
    channel = models.ForeignKey(
        "channel.Channel",
        on_delete=models.CASCADE,
    )
    
    # Metrics
    occurrence_count = models.IntegerField(default=0)
    confidence_score = models.FloatField()  # Computed confidence
    
    # Timestamps
    computed_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        app_label = "ai_search"
        unique_together = [["product_a", "product_b", "channel"]]
        indexes = [
            models.Index(fields=["product_a", "channel", "-confidence_score"]),
        ]
```

### 5.3 Relationships

```
Product ───────────── 1:1 ─────────────▶ ProductEmbedding
    │
    └── 1:N ──▶ ProductChannelListing ──▶ Channel
    │
    └── N:M ──▶ ProductCoOccurrence (self-referential via product_a/product_b)

User ──────────────── 1:1 ─────────────▶ UserSearchPreference
    │
    └── 1:N ──▶ SearchQuery

Channel ───────────── 1:N ─────────────▶ SearchQuery
         ───────────── 1:N ─────────────▶ ProductCoOccurrence
```

### 5.4 Database Schema Changes

**New Extension Required:**
```sql
CREATE EXTENSION IF NOT EXISTS vector;  -- pgvector extension
```

**New Tables:**
- `ai_search_productembedding`
- `ai_search_usersearchpreference`
- `ai_search_searchquery`
- `ai_search_productcooccurrence`

**Index Strategy:**
- IVFFlat index for vector similarity (optimal for 100K-1M products)
- Composite indexes for filtered queries
- GIN index on JSON preference fields

### 5.5 Data Migration Strategy

1. **pgvector Extension**: Require pgvector extension installation (documented in prerequisites)
2. **Initial Migration**: Create tables with Django migrations
3. **Backfill**: Celery task to generate embeddings for existing products in batches
4. **Co-occurrence**: Compute from historical orders (configurable date range)
5. **Rollback**: Drop ai_search tables (no existing schema changes)

---

## 6. API Design

### 6.1 GraphQL Endpoints Table

| Operation | Type | Path | Description | Auth Required |
|-----------|------|------|-------------|---------------|
| `aiSearch` | Query | `products.aiSearch` | Natural language product search | No (channel required) |
| `similarProducts` | Query | `product.similarProducts` | Get similar products by embedding | No (channel required) |
| `frequentlyBoughtTogether` | Query | `product.frequentlyBoughtTogether` | Co-purchase recommendations | No (channel required) |
| `personalizedRecommendations` | Query | `me.recommendations` | User-specific recommendations | Yes (customer) |
| `searchSuggestions` | Query | `aiSearchSuggestions` | Query refinement suggestions | No |
| `updateSearchPreferences` | Mutation | `accountUpdateSearchPreferences` | Update user preferences | Yes (customer) |
| `resetSearchPreferences` | Mutation | `accountResetSearchPreferences` | Clear user preferences | Yes (customer) |
| `regenerateProductEmbedding` | Mutation | `productRegenerateEmbedding` | Force regenerate embedding | Yes (MANAGE_PRODUCTS) |
| `searchAnalytics` | Query | `searchAnalytics` | Search performance metrics | Yes (MANAGE_PRODUCTS) |

### 6.2 GraphQL Schema Definitions

#### AI Search Query

```graphql
extend type Query {
  """
  Search products using natural language AI-powered search.
  Falls back to traditional search if AI confidence is low.
  """
  aiSearch(
    """Natural language search query (max 500 characters)"""
    query: String!
    """Channel slug for product availability"""
    channel: String!
    """Number of results to return"""
    first: Int = 20
    """Cursor for pagination"""
    after: String
    """Optional filters to apply"""
    filter: ProductFilterInput
    """Minimum relevance score (0.0-1.0)"""
    minRelevance: Float = 0.5
    """Include explanation for why products matched"""
    includeExplanations: Boolean = false
  ): AISearchResultConnection

  """
  Get search refinement suggestions based on current query.
  """
  aiSearchSuggestions(
    """Current search query"""
    query: String!
    """Channel slug"""
    channel: String!
    """Number of suggestions"""
    limit: Int = 5
  ): [AISearchSuggestion!]!
}
```

#### Similar Products Query

```graphql
extend type Product {
  """
  Get products similar to this one based on semantic similarity.
  """
  similarProducts(
    """Channel slug"""
    channel: String!
    """Number of similar products"""
    first: Int = 10
    """Minimum similarity score (0.0-1.0)"""
    minSimilarity: Float = 0.7
  ): ProductCountableConnection

  """
  Get products frequently bought together with this one.
  """
  frequentlyBoughtTogether(
    """Channel slug"""
    channel: String!
    """Number of recommendations"""
    first: Int = 5
  ): FrequentlyBoughtTogetherConnection
}
```

#### Personalized Recommendations

```graphql
extend type User {
  """
  Get personalized product recommendations for the user.
  """
  recommendations(
    """Channel slug"""
    channel: String!
    """Type of recommendations"""
    type: RecommendationType!
    """Number of recommendations"""
    first: Int = 10
  ): ProductCountableConnection

  """
  User's search preference settings.
  """
  searchPreferences: UserSearchPreference
}

enum RecommendationType {
  """Based on user's purchase history style"""
  BASED_ON_STYLE
  """New arrivals matching user preferences"""
  NEW_FOR_YOU
  """Products user viewed but didn't purchase"""
  CONTINUE_SHOPPING
  """Trending in user's preferred categories"""
  TRENDING_FOR_YOU
}
```

#### Mutations

```graphql
extend type Mutation {
  """
  Update user's search preferences for personalization.
  """
  accountUpdateSearchPreferences(
    input: SearchPreferencesInput!
  ): AccountUpdateSearchPreferencesResult

  """
  Reset user's search preferences to defaults.
  """
  accountResetSearchPreferences: AccountResetSearchPreferencesResult

  """
  Force regenerate embedding for a product (admin only).
  """
  productRegenerateEmbedding(
    """Product ID"""
    id: ID!
  ): ProductRegenerateEmbeddingResult
}

input SearchPreferencesInput {
  """Enable/disable personalization"""
  personalizationEnabled: Boolean
  """Preferred category IDs"""
  preferredCategories: [ID!]
  """Price range preferences"""
  priceRange: PriceRangeInput
  """Size preferences by category"""
  sizePreferences: JSONString
}

input PriceRangeInput {
  min: Float
  max: Float
}
```

#### Types

```graphql
type AISearchResult {
  """The matched product"""
  product: Product!
  """Relevance score (0.0-1.0)"""
  relevanceScore: Float!
  """Explanation of why this product matched (if requested)"""
  explanation: String
  """Extracted requirements that matched"""
  matchedRequirements: [String!]
}

type AISearchResultConnection {
  edges: [AISearchResultEdge!]!
  pageInfo: PageInfo!
  totalCount: Int!
  """Whether AI search was used (vs fallback)"""
  usedAISearch: Boolean!
  """Suggested refinements for the query"""
  suggestedRefinements: [String!]
  """Extracted intent from the query"""
  parsedIntent: ParsedSearchIntent
}

type AISearchResultEdge {
  node: AISearchResult!
  cursor: String!
}

type ParsedSearchIntent {
  """Product category inferred from query"""
  inferredCategory: String
  """Attributes extracted from query"""
  extractedAttributes: [ExtractedAttribute!]
  """Price constraints mentioned"""
  priceConstraint: PriceConstraint
  """Occasion/use case mentioned"""
  occasion: String
}

type ExtractedAttribute {
  name: String!
  value: String!
  confidence: Float!
}

type PriceConstraint {
  type: PriceConstraintType!
  value: Float
}

enum PriceConstraintType {
  UNDER
  AROUND
  OVER
  BETWEEN
}

type AISearchSuggestion {
  """Suggested query text"""
  text: String!
  """Type of suggestion"""
  type: SuggestionType!
}

enum SuggestionType {
  REFINEMENT
  ALTERNATIVE
  BROADER
  NARROWER
}

type FrequentlyBoughtTogetherConnection {
  edges: [FrequentlyBoughtTogetherEdge!]!
  pageInfo: PageInfo!
}

type FrequentlyBoughtTogetherEdge {
  node: Product!
  cursor: String!
  """How often bought together"""
  coOccurrenceCount: Int!
  """Confidence score"""
  confidence: Float!
}

type UserSearchPreference {
  """Whether personalization is enabled"""
  personalizationEnabled: Boolean!
  """Preferred categories"""
  preferredCategories: [Category!]
  """Price range preferences"""
  priceRange: PriceRange
  """Last updated timestamp"""
  updatedAt: DateTime!
}

type PriceRange {
  min: Float
  max: Float
}

type AccountUpdateSearchPreferencesResult {
  searchPreferences: UserSearchPreference
  errors: [AccountError!]!
}

type AccountResetSearchPreferencesResult {
  success: Boolean!
  errors: [AccountError!]!
}

type ProductRegenerateEmbeddingResult {
  product: Product
  """Job ID for tracking embedding generation"""
  jobId: String
  errors: [ProductError!]!
}
```

### 6.3 Request/Response Examples

#### AI Search Request

```graphql
query AISearch($query: String!, $channel: String!) {
  aiSearch(
    query: $query
    channel: $channel
    first: 10
    includeExplanations: true
  ) {
    edges {
      node {
        relevanceScore
        explanation
        matchedRequirements
        product {
          id
          name
          slug
          thumbnail {
            url
          }
          defaultVariant {
            pricing {
              price {
                gross {
                  amount
                  currency
                }
              }
            }
          }
        }
      }
    }
    totalCount
    usedAISearch
    suggestedRefinements
    parsedIntent {
      inferredCategory
      extractedAttributes {
        name
        value
        confidence
      }
      occasion
    }
    pageInfo {
      hasNextPage
      endCursor
    }
  }
}
```

**Variables:**
```json
{
  "query": "comfortable running shoes for flat feet under $150",
  "channel": "default-channel"
}
```

**Response:**
```json
{
  "data": {
    "aiSearch": {
      "edges": [
        {
          "node": {
            "relevanceScore": 0.94,
            "explanation": "Matches 'running shoes' category with 'arch support' for flat feet, priced at $129",
            "matchedRequirements": ["running shoes", "flat feet support", "under $150"],
            "product": {
              "id": "UHJvZHVjdDoxMjM=",
              "name": "CloudRunner Pro - Stability Edition",
              "slug": "cloudrunner-pro-stability",
              "thumbnail": {
                "url": "https://..."
              },
              "defaultVariant": {
                "pricing": {
                  "price": {
                    "gross": {
                      "amount": 129.00,
                      "currency": "USD"
                    }
                  }
                }
              }
            }
          }
        }
      ],
      "totalCount": 23,
      "usedAISearch": true,
      "suggestedRefinements": [
        "Show me options with more cushioning",
        "Include trail running options",
        "Show wider width options"
      ],
      "parsedIntent": {
        "inferredCategory": "Athletic Footwear > Running",
        "extractedAttributes": [
          {"name": "foot_type", "value": "flat_feet", "confidence": 0.95},
          {"name": "activity", "value": "running", "confidence": 0.98}
        ],
        "occasion": null
      },
      "pageInfo": {
        "hasNextPage": true,
        "endCursor": "YXJyYXljb25uZWN0aW9uOjk="
      }
    }
  }
}
```

#### Similar Products Request

```graphql
query SimilarProducts($productId: ID!, $channel: String!) {
  product(id: $productId, channel: $channel) {
    id
    name
    similarProducts(channel: $channel, first: 5, minSimilarity: 0.75) {
      edges {
        node {
          id
          name
          slug
          thumbnail { url }
        }
      }
    }
  }
}
```

### 6.4 Error Response Format

Following constitution pattern (Section 8.4):

```python
# ai_search/error_codes.py
from enum import Enum

class AISearchErrorCode(Enum):
    """Error codes for AI search operations."""
    AI_SERVICE_UNAVAILABLE = "ai_service_unavailable"
    EMBEDDING_GENERATION_FAILED = "embedding_generation_failed"
    INVALID_QUERY = "invalid_query"
    QUERY_TOO_LONG = "query_too_long"
    NO_EMBEDDINGS_AVAILABLE = "no_embeddings_available"
    PERSONALIZATION_DISABLED = "personalization_disabled"
    CHANNEL_REQUIRED = "channel_required"
    PRODUCT_NOT_FOUND = "product_not_found"
    RATE_LIMITED = "rate_limited"
```

**GraphQL Error Type:**
```graphql
type AISearchError {
  field: String
  message: String
  code: AISearchErrorCode!
}

enum AISearchErrorCode {
  AI_SERVICE_UNAVAILABLE
  EMBEDDING_GENERATION_FAILED
  INVALID_QUERY
  QUERY_TOO_LONG
  NO_EMBEDDINGS_AVAILABLE
  PERSONALIZATION_DISABLED
  CHANNEL_REQUIRED
  PRODUCT_NOT_FOUND
  RATE_LIMITED
}
```

---

## 7. UI Components

> **Note:** This is a headless e-commerce backend. UI components are guidance for storefront implementations.

### 7.1 Component Hierarchy

```
StorefrontApp
├── SearchBar
│   ├── NaturalLanguageInput
│   ├── SearchSuggestions
│   └── VoiceSearchButton (Phase 2)
├── SearchResultsPage
│   ├── ParsedIntentBanner
│   ├── AISearchResultsList
│   │   └── AISearchResultCard
│   │       ├── RelevanceIndicator
│   │       └── MatchExplanation
│   ├── RefinementSuggestions
│   └── FallbackNotice
├── ProductDetailPage
│   ├── SimilarProductsCarousel
│   └── FrequentlyBoughtTogetherSection
├── Homepage
│   └── PersonalizedRecommendations
│       ├── BasedOnStyleSection
│       ├── NewForYouSection
│       └── TrendingForYouSection
└── AccountSettings
    └── SearchPreferencesForm
```

### 7.2 Component Details

| Component | Purpose | API Query | Key Props |
|-----------|---------|-----------|-----------|
| `NaturalLanguageInput` | Text input with character counter | n/a | `maxLength=500`, `placeholder` |
| `SearchSuggestions` | Dropdown with AI suggestions | `aiSearchSuggestions` | `suggestions[]`, `onSelect` |
| `ParsedIntentBanner` | Shows extracted search intent | Part of `aiSearch` | `parsedIntent`, `onRefine` |
| `AISearchResultCard` | Product card with relevance | Part of `aiSearch` | `product`, `relevanceScore`, `explanation` |
| `MatchExplanation` | "Why we picked this" tooltip | Part of `aiSearch` | `explanation`, `matchedRequirements` |
| `RefinementSuggestions` | Clickable refinement chips | Part of `aiSearch` | `suggestions[]`, `onSelect` |
| `SimilarProductsCarousel` | Horizontal product scroll | `similarProducts` | `productId`, `channel` |
| `FrequentlyBoughtTogetherSection` | Bundle suggestions | `frequentlyBoughtTogether` | `productId`, `channel` |
| `PersonalizedRecommendations` | User-specific recs | `me.recommendations` | `type`, `channel` |
| `SearchPreferencesForm` | Preference management | `accountUpdateSearchPreferences` | `currentPrefs`, `onSave` |

### 7.3 State Management Approach

**Recommended Pattern (for React storefronts):**

```typescript
// Search state management
interface AISearchState {
  query: string;
  results: AISearchResult[];
  parsedIntent: ParsedSearchIntent | null;
  isLoading: boolean;
  usedAISearch: boolean;
  suggestedRefinements: string[];
  error: AISearchError | null;
}

// Personalization state
interface PersonalizationState {
  preferences: UserSearchPreference | null;
  isEnabled: boolean;
  isLoading: boolean;
}

// Recommendation state (per type)
interface RecommendationState {
  [RecommendationType.BASED_ON_STYLE]: Product[];
  [RecommendationType.NEW_FOR_YOU]: Product[];
  // ... etc
}
```

### 7.4 Mockup References

**Search Results Page Wireframe:**
```
┌─────────────────────────────────────────────────────────────┐
│  🔍 "comfortable shoes for standing all day"          [🎤]  │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ 🤖 We understood: Footwear • Comfort • Long wear    │   │
│  │    Refine: [+ More cushion] [+ Arch support] [< $X] │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  23 results • Powered by AI search                          │
│                                                             │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │  [img]   │  │  [img]   │  │  [img]   │  │  [img]   │   │
│  │          │  │          │  │          │  │          │   │
│  │ Product1 │  │ Product2 │  │ Product3 │  │ Product4 │   │
│  │ ⭐ 94%   │  │ ⭐ 91%   │  │ ⭐ 89%   │  │ ⭐ 87%   │   │
│  │ $89.00   │  │ $129.00  │  │ $75.00   │  │ $110.00  │   │
│  │ ℹ️ Why?  │  │ ℹ️ Why?  │  │ ℹ️ Why?  │  │ ℹ️ Why?  │   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Product Page - Recommendations Wireframe:**
```
┌─────────────────────────────────────────────────────────────┐
│                    Product Detail                            │
│  ┌────────────────────────────────────────────────────────┐ │
│  │                                                        │ │
│  │   [Product Image]        Product Name                  │ │
│  │                          $XX.XX                        │ │
│  │                          [Add to Cart]                 │ │
│  │                                                        │ │
│  └────────────────────────────────────────────────────────┘ │
│                                                             │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ │
│                                                             │
│  Frequently Bought Together                                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                  │
│  │  [img]   │  │  [img]   │  │  [img]   │  = $XXX.XX      │
│  │ Current  │ +│ Product2 │ +│ Product3 │  [Add All]      │
│  └──────────┘  └──────────┘  └──────────┘                  │
│                                                             │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ │
│                                                             │
│  Similar Products You Might Like                    [→ See all]
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │  [img]   │  │  [img]   │  │  [img]   │  │  [img]   │   │
│  │ Similar1 │  │ Similar2 │  │ Similar3 │  │ Similar4 │   │
│  │ 92% match│  │ 89% match│  │ 87% match│  │ 85% match│   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 8. Azure Infrastructure

### 8.1 Azure Services Table

| Service | Purpose | SKU/Tier | Justification |
|---------|---------|----------|---------------|
| Azure OpenAI Service | Embeddings & query processing | S0 | text-embedding-ada-002, GPT-4 for intent parsing |
| Azure Database for PostgreSQL | Primary database with pgvector | Flexible Server, GP_Gen5_4 | pgvector extension support |
| Azure Cache for Redis | Caching & Celery broker | Standard C1 | Session cache, embedding cache |
| Azure Container Apps | Application hosting | Consumption | Serverless scaling for API |
| Azure Container Registry | Docker image storage | Basic | CI/CD image management |
| Azure Key Vault | Secrets management | Standard | API keys, connection strings |
| Azure Monitor | Logging & metrics | Pay-as-you-go | Application Insights |
| Azure Blob Storage | Media & backups | Standard_LRS | Product images, ML artifacts |

### 8.2 Infrastructure Diagram

```
                                    ┌─────────────────┐
                                    │   Azure Front   │
                                    │     Door        │
                                    └────────┬────────┘
                                             │
                                             ▼
┌────────────────────────────────────────────────────────────────────┐
│                        Azure Container Apps                         │
│  ┌──────────────────────┐    ┌──────────────────────┐              │
│  │    Saleor API        │    │   Celery Workers     │              │
│  │  (Container App)     │    │  (Container App)     │              │
│  │                      │    │                      │              │
│  │  - GraphQL endpoint  │    │  - Embedding tasks   │              │
│  │  - AI Search service │    │  - Recommendation    │              │
│  │                      │    │    computation       │              │
│  └──────────┬───────────┘    └──────────┬───────────┘              │
│             │                           │                          │
└─────────────┼───────────────────────────┼──────────────────────────┘
              │                           │
              ▼                           ▼
┌─────────────────────────────────────────────────────────────────────┐
│                         Data & AI Layer                              │
│                                                                      │
│  ┌────────────────────┐  ┌───────────────┐  ┌────────────────────┐ │
│  │ Azure Database for │  │ Azure Cache   │  │  Azure OpenAI      │ │
│  │ PostgreSQL         │  │ for Redis     │  │  Service           │ │
│  │                    │  │               │  │                    │ │
│  │ - Product data     │  │ - Query cache │  │ - Embeddings API   │ │
│  │ - pgvector indexes │  │ - Session     │  │ - Chat completions │ │
│  │ - Embeddings       │  │ - Celery      │  │   (intent parsing) │ │
│  └────────────────────┘  └───────────────┘  └────────────────────┘ │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
              │
              ▼
┌─────────────────────────────────────────────────────────────────────┐
│                       Supporting Services                            │
│                                                                      │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐  │
│  │  Azure Key Vault │  │  Azure Monitor   │  │  Azure Blob      │  │
│  │                  │  │                  │  │  Storage         │  │
│  │  - API keys      │  │  - App Insights  │  │                  │  │
│  │  - DB secrets    │  │  - Log Analytics │  │  - Media files   │  │
│  │  - OpenAI keys   │  │  - Alerts        │  │  - Backups       │  │
│  └──────────────────┘  └──────────────────┘  └──────────────────┘  │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

### 8.3 Bicep Modules to Create

| Module | File | Resources |
|--------|------|-----------|
| Main | `main.bicep` | Orchestrates all modules |
| Networking | `modules/network.bicep` | VNet, subnets, private endpoints |
| Database | `modules/database.bicep` | PostgreSQL Flexible Server with pgvector |
| Cache | `modules/cache.bicep` | Azure Cache for Redis |
| Container Apps | `modules/container-apps.bicep` | Container App Environment, Apps |
| OpenAI | `modules/openai.bicep` | Azure OpenAI account, deployments |
| Monitoring | `modules/monitoring.bicep` | Log Analytics, App Insights |
| KeyVault | `modules/keyvault.bicep` | Key Vault with secrets |
| Storage | `modules/storage.bicep` | Blob storage account |

**Sample Bicep Structure:**
```bicep
// main.bicep
targetScope = 'subscription'

param environmentName string
param location string = 'eastus2'

// Resource Group
resource rg 'Microsoft.Resources/resourceGroups@2021-04-01' = {
  name: 'rg-saleor-ai-${environmentName}'
  location: location
}

// Module deployments
module network 'modules/network.bicep' = { ... }
module database 'modules/database.bicep' = { ... }
module cache 'modules/cache.bicep' = { ... }
module openai 'modules/openai.bicep' = { ... }
module containerApps 'modules/container-apps.bicep' = { ... }
module monitoring 'modules/monitoring.bicep' = { ... }
module keyvault 'modules/keyvault.bicep' = { ... }
```

### 8.4 Environment Configuration

| Variable | Dev | Staging | Production |
|----------|-----|---------|------------|
| `AZURE_OPENAI_ENDPOINT` | `https://xxx-dev.openai.azure.com/` | `https://xxx-stg.openai.azure.com/` | `https://xxx-prod.openai.azure.com/` |
| `AZURE_OPENAI_DEPLOYMENT_EMBEDDING` | `text-embedding-ada-002` | `text-embedding-ada-002` | `text-embedding-ada-002` |
| `AZURE_OPENAI_DEPLOYMENT_CHAT` | `gpt-4` | `gpt-4` | `gpt-4` |
| `AZURE_OPENAI_API_VERSION` | `2024-02-01` | `2024-02-01` | `2024-02-01` |
| `DATABASE_URL` | (Azure PostgreSQL Dev) | (Azure PostgreSQL Stg) | (Azure PostgreSQL Prod) |
| `REDIS_URL` | (Azure Redis Dev) | (Azure Redis Stg) | (Azure Redis Prod) |
| `EMBEDDING_DIMENSIONS` | `1536` | `1536` | `1536` |
| `EMBEDDING_BATCH_SIZE` | `50` | `100` | `100` |
| `AI_SEARCH_FALLBACK_THRESHOLD` | `0.3` | `0.4` | `0.5` |
| `SEARCH_CACHE_TTL_SECONDS` | `60` | `300` | `300` |

---

## 9. Implementation Phases

### Phase 1: Project Setup (Week 1)

- [ ] Create `saleor/ai_search/` app directory structure
- [ ] Create `saleor/graphql/ai_search/` GraphQL structure
- [ ] Add pgvector to database requirements documentation
- [ ] Create initial Django app configuration
- [ ] Add AI search dependencies to `pyproject.toml`
- [ ] Create plugin base classes
- [ ] Set up development environment variables
- [ ] Configure Celery queues for AI tasks
- [ ] Write initial README and setup documentation

### Phase 2: Data Layer (Week 2)

- [ ] Implement `ProductEmbedding` model
- [ ] Implement `UserSearchPreference` model
- [ ] Implement `SearchQuery` model (analytics)
- [ ] Implement `ProductCoOccurrence` model
- [ ] Create Django migrations
- [ ] Set up pgvector indexes
- [ ] Implement model managers with custom querysets
- [ ] Create data fixtures for testing
- [ ] Write model unit tests

### Phase 3: Business Logic (Weeks 3-4)

- [ ] Implement `AISearchPlugin` base class
- [ ] Implement `AzureOpenAISearchPlugin`
- [ ] Implement `OpenAISearchPlugin`
- [ ] Create `EmbeddingService` class
- [ ] Create `AISearchService` class
- [ ] Create `RecommendationEngine` class
- [ ] Implement search fallback logic
- [ ] Implement query intent parsing
- [ ] Implement relevance scoring
- [ ] Implement explanation generation
- [ ] Implement similar products logic
- [ ] Implement frequently bought together logic
- [ ] Implement personalized recommendations
- [ ] Create co-occurrence analyzer
- [ ] Write business logic unit tests

### Phase 4: API Layer (Week 5)

- [ ] Create GraphQL types for AI search
- [ ] Implement `aiSearch` query resolver
- [ ] Implement `aiSearchSuggestions` query resolver
- [ ] Implement `similarProducts` resolver
- [ ] Implement `frequentlyBoughtTogether` resolver
- [ ] Implement `recommendations` resolver
- [ ] Implement `searchPreferences` resolver
- [ ] Create `accountUpdateSearchPreferences` mutation
- [ ] Create `accountResetSearchPreferences` mutation
- [ ] Create `productRegenerateEmbedding` mutation
- [ ] Implement error handling per constitution
- [ ] Create DataLoaders for batched queries
- [ ] Write GraphQL integration tests

### Phase 5: Background Tasks (Week 6)

- [ ] Implement `generate_product_embedding_task`
- [ ] Implement `batch_generate_embeddings_task`
- [ ] Implement `update_co_occurrence_task`
- [ ] Implement `compute_user_style_embedding_task`
- [ ] Configure Celery Beat schedules
- [ ] Implement product signal handlers
- [ ] Set up task monitoring
- [ ] Write task unit tests
- [ ] Test task idempotency

### Phase 6: Infrastructure (Week 7)

- [ ] Create Bicep modules for Azure resources
- [ ] Configure Azure OpenAI deployment
- [ ] Set up Azure PostgreSQL with pgvector
- [ ] Configure Azure Cache for Redis
- [ ] Set up Azure Container Apps
- [ ] Configure Azure Key Vault secrets
- [ ] Set up Azure Monitor and Application Insights
- [ ] Create deployment pipelines
- [ ] Test infrastructure provisioning
- [ ] Document infrastructure setup

### Phase 7: Documentation & Polish (Week 8)

- [ ] Complete README.md with setup instructions
- [ ] Write INTEGRATION.md for storefront developers
- [ ] Document API endpoints with examples
- [ ] Create plugin development guide
- [ ] Write troubleshooting guide
- [ ] Performance tuning documentation
- [ ] Security review and documentation
- [ ] Final code review
- [ ] Load testing
- [ ] Bug fixes and polish

---

## 10. File Structure

### 10.1 Complete Directory Tree

```
saleor/
├── ai_search/                          # New Django app
│   ├── __init__.py                     # App constants, version
│   ├── apps.py                         # Django app config
│   ├── error_codes.py                  # AISearchErrorCode enum
│   ├── models.py                       # Django models
│   ├── managers.py                     # Custom model managers
│   ├── search.py                       # AI search service
│   ├── embeddings.py                   # Embedding generation
│   ├── recommendations.py              # Recommendation engine
│   ├── intent.py                       # Query intent parsing
│   ├── tasks.py                        # Celery tasks
│   ├── signals.py                      # Django signals
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── text.py                     # Text processing utilities
│   │   └── vector.py                   # Vector operations
│   ├── plugins/
│   │   ├── __init__.py
│   │   ├── base.py                     # AISearchPlugin base class
│   │   ├── azure_openai.py             # Azure OpenAI implementation
│   │   └── openai.py                   # OpenAI implementation
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── conftest.py                 # Test configuration
│   │   ├── fixtures/
│   │   │   ├── __init__.py
│   │   │   ├── embeddings.py           # Embedding fixtures
│   │   │   ├── preferences.py          # Preference fixtures
│   │   │   └── search.py               # Search fixtures
│   │   ├── test_models.py
│   │   ├── test_search.py
│   │   ├── test_embeddings.py
│   │   ├── test_recommendations.py
│   │   ├── test_intent.py
│   │   ├── test_tasks.py
│   │   └── test_plugins.py
│   └── migrations/
│       ├── __init__.py
│       └── 0001_initial.py             # Initial migration
│
├── graphql/
│   └── ai_search/                      # New GraphQL module
│       ├── __init__.py
│       ├── schema.py                   # Query/Mutation classes
│       ├── types/
│       │   ├── __init__.py
│       │   ├── search.py               # AISearchResult types
│       │   ├── recommendations.py      # Recommendation types
│       │   └── preferences.py          # UserSearchPreference type
│       ├── mutations/
│       │   ├── __init__.py
│       │   ├── preferences.py          # Preference mutations
│       │   └── embedding.py            # Embedding mutations
│       ├── resolvers.py                # Resolver functions
│       ├── filters.py                  # Filter input types
│       ├── enums.py                    # GraphQL enums
│       ├── dataloaders/
│       │   ├── __init__.py
│       │   ├── embeddings.py           # ProductEmbeddingLoader
│       │   └── recommendations.py      # RecommendationLoader
│       └── tests/
│           ├── __init__.py
│           ├── test_ai_search_query.py
│           ├── test_recommendations_query.py
│           ├── test_preferences_mutation.py
│           └── fixtures.py
│
├── plugins/                            # Extend existing plugin system
│   └── ai_search/
│       ├── __init__.py
│       └── plugin.py                   # Plugin manager integration
│
└── ... (existing saleor structure)

infra/                                   # Infrastructure as Code
├── main.bicep                           # Main orchestration
├── main.bicepparam                      # Parameters file
└── modules/
    ├── network.bicep
    ├── database.bicep
    ├── cache.bicep
    ├── container-apps.bicep
    ├── openai.bicep
    ├── monitoring.bicep
    ├── keyvault.bicep
    └── storage.bicep

docs/
├── implementation-plan.md              # This document
├── README.md                           # Setup guide
├── INTEGRATION.md                      # Storefront integration
├── API.md                              # API reference
└── TROUBLESHOOTING.md                  # Common issues
```

### 10.2 Key Files Table

| File | Purpose |
|------|---------|
| `ai_search/models.py` | ProductEmbedding, UserSearchPreference, SearchQuery, ProductCoOccurrence |
| `ai_search/search.py` | Main AI search orchestration, fallback logic |
| `ai_search/embeddings.py` | Embedding generation and storage |
| `ai_search/recommendations.py` | All recommendation algorithms |
| `ai_search/intent.py` | Query parsing, requirement extraction |
| `ai_search/tasks.py` | Celery tasks for background processing |
| `ai_search/plugins/base.py` | Abstract AISearchPlugin class |
| `ai_search/plugins/azure_openai.py` | Azure OpenAI provider implementation |
| `graphql/ai_search/schema.py` | GraphQL query and mutation definitions |
| `graphql/ai_search/types/search.py` | AISearchResult, ParsedIntent types |
| `graphql/ai_search/resolvers.py` | All GraphQL resolvers |
| `infra/main.bicep` | Azure infrastructure definition |

---

## 11. Testing Strategy

### 11.1 Test Categories Table

| Category | Tools | Coverage Target | Focus Areas |
|----------|-------|-----------------|-------------|
| Unit Tests | pytest, pytest-mock | 85% | Models, services, utilities |
| Integration Tests | pytest-django, pytest-asyncio | 80% | Database operations, API endpoints |
| GraphQL Tests | pytest, graphql-core | 90% | All queries and mutations |
| Plugin Tests | pytest-mock | 85% | Provider abstraction, fallback |
| Task Tests | pytest-celery | 80% | Async tasks, idempotency |
| Performance Tests | locust, pytest-benchmark | N/A | Search latency, embedding throughput |
| Contract Tests | pytest | 100% | Constitution compliance |

### 11.2 Test Files to Create

| Test File | Purpose | Key Test Cases |
|-----------|---------|----------------|
| `ai_search/tests/test_models.py` | Model unit tests | CRUD, constraints, indexes |
| `ai_search/tests/test_search.py` | Search service tests | AI search, fallback, ranking |
| `ai_search/tests/test_embeddings.py` | Embedding service tests | Generation, storage, retrieval |
| `ai_search/tests/test_recommendations.py` | Recommendation tests | Similar, bought together, personalized |
| `ai_search/tests/test_intent.py` | Intent parsing tests | Query parsing, requirement extraction |
| `ai_search/tests/test_tasks.py` | Celery task tests | Embedding tasks, idempotency |
| `ai_search/tests/test_plugins.py` | Plugin tests | Base class, providers, errors |
| `graphql/ai_search/tests/test_ai_search_query.py` | GraphQL query tests | aiSearch, pagination, filters |
| `graphql/ai_search/tests/test_recommendations_query.py` | Recommendation query tests | similarProducts, frequentlyBoughtTogether |
| `graphql/ai_search/tests/test_preferences_mutation.py` | Mutation tests | Update, reset preferences |

### 11.3 Test Patterns (Per Constitution Section 9.2)

**Given/When/Then Structure:**
```python
def test_ai_search_returns_relevant_products(
    product_list_with_embeddings,
    channel_USD,
    ai_search_plugin_mock,
):
    # given
    query = "comfortable running shoes"
    channel = channel_USD
    
    # when
    results = ai_search_products(
        query=query,
        channel_slug=channel.slug,
        limit=10,
    )
    
    # then
    assert len(results) > 0
    assert results[0].relevance_score >= 0.5
    assert "running" in results[0].product.name.lower() or \
           "running" in results[0].product.description_plaintext.lower()
```

**Fixture Pattern:**
```python
# ai_search/tests/fixtures/embeddings.py
import pytest
import numpy as np
from ai_search.models import ProductEmbedding

@pytest.fixture
def product_embedding(product):
    """Create a product with embedding."""
    embedding = ProductEmbedding.objects.create(
        product=product,
        embedding=np.random.rand(1536).tolist(),
        embedding_model="text-embedding-ada-002",
        embedding_version="1.0",
        source_text_hash="abc123",
    )
    return embedding

@pytest.fixture
def product_list_with_embeddings(product_list):
    """Create embeddings for a list of products."""
    embeddings = []
    for product in product_list:
        embedding = ProductEmbedding.objects.create(
            product=product,
            embedding=np.random.rand(1536).tolist(),
            embedding_model="text-embedding-ada-002",
            embedding_version="1.0",
            source_text_hash=f"hash_{product.id}",
        )
        embeddings.append(embedding)
    return product_list

@pytest.fixture
def ai_search_plugin_mock(mocker):
    """Mock AI search plugin for testing without external API."""
    mock_plugin = mocker.MagicMock()
    mock_plugin.generate_embedding.return_value = np.random.rand(1536).tolist()
    mock_plugin.parse_intent.return_value = {
        "inferred_category": "Footwear",
        "extracted_attributes": [{"name": "type", "value": "running", "confidence": 0.9}],
    }
    return mock_plugin
```

**GraphQL Test Pattern:**
```python
# graphql/ai_search/tests/test_ai_search_query.py
AI_SEARCH_QUERY = """
    query AISearch($query: String!, $channel: String!, $first: Int!) {
        aiSearch(query: $query, channel: $channel, first: $first) {
            edges {
                node {
                    relevanceScore
                    product {
                        id
                        name
                    }
                }
            }
            totalCount
            usedAISearch
        }
    }
"""

def test_ai_search_query(
    api_client,
    product_list_with_embeddings,
    channel_USD,
    ai_search_plugin_mock,
):
    # given
    variables = {
        "query": "comfortable shoes",
        "channel": channel_USD.slug,
        "first": 10,
    }
    
    # when
    response = api_client.post_graphql(AI_SEARCH_QUERY, variables)
    content = get_graphql_content(response)
    
    # then
    data = content["data"]["aiSearch"]
    assert data["totalCount"] > 0
    assert data["usedAISearch"] is True
    assert len(data["edges"]) <= 10
    for edge in data["edges"]:
        assert edge["node"]["relevanceScore"] >= 0.0
        assert edge["node"]["relevanceScore"] <= 1.0
```

### 11.4 Mocking Strategy

| External Dependency | Mocking Approach | Fixture Name |
|---------------------|------------------|--------------|
| Azure OpenAI API | pytest-mock with response fixtures | `azure_openai_mock` |
| OpenAI API | pytest-mock with response fixtures | `openai_mock` |
| pgvector operations | Real database (test DB) | N/A |
| Redis cache | fakeredis or real test instance | `redis_mock` |
| Celery tasks | pytest-celery with eager mode | `celery_app` |

**AI Provider Mock Example:**
```python
@pytest.fixture
def azure_openai_mock(mocker):
    """Mock Azure OpenAI API responses."""
    mock_response = mocker.MagicMock()
    mock_response.data = [
        mocker.MagicMock(embedding=np.random.rand(1536).tolist())
    ]
    
    mock_client = mocker.patch("ai_search.plugins.azure_openai.AzureOpenAI")
    mock_client.return_value.embeddings.create.return_value = mock_response
    
    return mock_client
```

### 11.5 Test Data Approach

**Product Test Data:**
- Use Faker for realistic product names and descriptions
- Create category hierarchies matching production patterns
- Include edge cases: no description, special characters, multiple languages

**Embedding Test Data:**
- Use fixed random seed for reproducible vectors
- Include edge cases: zero vectors, normalized vs unnormalized
- Pre-compute similarity scores for validation

**Order History Test Data:**
- Create realistic purchase patterns for co-occurrence testing
- Include single-item orders and multi-item orders
- Test with various date ranges

**Test Data Generation:**
```python
# ai_search/tests/fixtures/search.py
from faker import Faker

fake = Faker()

@pytest.fixture
def search_test_products(product_type, category, channel_USD):
    """Generate diverse products for search testing."""
    products_data = [
        {"name": "Running Shoes Pro", "desc": "Comfortable shoes for marathon runners"},
        {"name": "Walking Sneakers", "desc": "Casual shoes for everyday comfort"},
        {"name": "Hiking Boots", "desc": "Durable boots for mountain trails"},
        {"name": "Dress Shoes", "desc": "Elegant formal footwear for business"},
        {"name": "Sandals Beach", "desc": "Open toe summer footwear"},
    ]
    
    products = []
    for data in products_data:
        product = Product.objects.create(
            name=data["name"],
            slug=slugify(data["name"]),
            description_plaintext=data["desc"],
            product_type=product_type,
            category=category,
        )
        ProductChannelListing.objects.create(
            product=product,
            channel=channel_USD,
            is_published=True,
            visible_in_listings=True,
        )
        products.append(product)
    
    return products
```

### 11.6 Running Tests

```bash
# Run all AI search tests
pytest saleor/ai_search/tests/ --reuse-db -v

# Run GraphQL tests
pytest saleor/graphql/ai_search/tests/ --reuse-db -v

# Run with coverage
pytest saleor/ai_search/ saleor/graphql/ai_search/ --cov=saleor.ai_search --cov=saleor.graphql.ai_search --reuse-db

# Run performance benchmarks
pytest saleor/ai_search/tests/test_performance.py --benchmark-only

# Run specific test
pytest saleor/ai_search/tests/test_search.py::test_ai_search_fallback_on_error --reuse-db -v
```

---

## 12. Documentation Deliverables

### 12.1 Required Documents Table

| Document | Audience | Location | Purpose |
|----------|----------|----------|---------|
| README.md | Developers | `docs/README.md` | Setup and quick start |
| INTEGRATION.md | Storefront devs | `docs/INTEGRATION.md` | Client integration guide |
| API.md | API consumers | `docs/API.md` | Complete API reference |
| PLUGIN_DEVELOPMENT.md | Extension devs | `docs/PLUGIN_DEVELOPMENT.md` | Custom provider guide |
| TROUBLESHOOTING.md | Operations | `docs/TROUBLESHOOTING.md` | Common issues and fixes |
| INFRASTRUCTURE.md | DevOps | `docs/INFRASTRUCTURE.md` | Azure deployment guide |
| PERFORMANCE.md | Architects | `docs/PERFORMANCE.md` | Tuning and optimization |

### 12.2 README.md Outline

```markdown
# AI-Powered Product Search & Recommendations

## Overview
Brief description of the feature and its capabilities.

## Features
- Natural language product search
- Semantic similarity matching
- Personalized recommendations
- "Frequently Bought Together"
- Graceful fallback to traditional search

## Prerequisites
- PostgreSQL 12+ with pgvector extension
- Redis 5+
- AI provider account (Azure OpenAI or OpenAI)

## Quick Start

### 1. Install Dependencies
```bash
uv pip install -e ".[ai-search]"
```

### 2. Configure Environment
```bash
export AZURE_OPENAI_ENDPOINT=https://...
export AZURE_OPENAI_API_KEY=...
export AZURE_OPENAI_DEPLOYMENT_EMBEDDING=text-embedding-ada-002
```

### 3. Run Migrations
```bash
python manage.py migrate ai_search
```

### 4. Generate Initial Embeddings
```bash
python manage.py generate_embeddings --batch-size=100
```

### 5. Verify Setup
```graphql
query {
  aiSearch(query: "test", channel: "default-channel", first: 5) {
    totalCount
    usedAISearch
  }
}
```

## Configuration Options
Table of all configuration environment variables.

## Architecture
High-level architecture diagram and explanation.

## Development
Instructions for local development and testing.

## Deployment
Link to INFRASTRUCTURE.md for Azure deployment.

## Contributing
Guidelines for contributing to the feature.

## License
License information.
```

### 12.3 INTEGRATION.md Outline

```markdown
# Storefront Integration Guide

## Overview
How to integrate AI search into your storefront application.

## GraphQL Queries

### AI Search
Complete example with variables and response handling.

### Similar Products
Example of adding similar products to PDP.

### Frequently Bought Together
Example of bundle suggestions.

### Personalized Recommendations
Example of user-specific recommendations.

## React Integration Examples

### Search Component
```tsx
// Complete React component example
```

### Recommendation Carousel
```tsx
// Complete React component example
```

## Error Handling
How to handle AI search errors gracefully.

## Caching Recommendations
Best practices for client-side caching.

## Analytics Integration
How to track search and recommendation engagement.

## Personalization Opt-out
Implementing user privacy controls.

## Performance Considerations
Tips for optimal frontend performance.

## Troubleshooting
Common integration issues and solutions.
```

---

## 13. Risks & Mitigations

### 13.1 Risks Table

| ID | Risk | Likelihood | Impact | Mitigation |
|----|------|------------|--------|------------|
| R1 | AI provider API latency degrades UX | Medium | High | Implement caching, timeout with fallback, async query embedding |
| R2 | AI provider rate limiting during high traffic | Medium | High | Implement request queuing, caching, rate limit handling |
| R3 | Embedding costs exceed budget | Medium | Medium | Batch processing, embedding caching, usage monitoring |
| R4 | pgvector performance degrades with scale | Low | High | Index tuning, partitioning strategy, monitoring |
| R5 | Product data changes faster than embeddings update | Medium | Medium | Signal-based dirty marking, configurable update frequency |
| R6 | Poor search quality for niche product domains | Medium | Medium | Custom training data, feedback loop, manual tuning |
| R7 | Privacy concerns with user preference data | Low | High | Encryption, opt-out mechanism, data retention policy |
| R8 | Plugin provider lock-in | Low | Medium | Abstract interface design, multiple provider support |
| R9 | Migration complexity from existing search | Medium | Medium | Gradual rollout, A/B testing, fallback preservation |
| R10 | Team unfamiliarity with vector databases | Medium | Low | Documentation, training, code reviews |

### 13.2 Open Questions

| ID | Question | Owner | Due Date | Status |
|----|----------|-------|----------|--------|
| Q1 | What is the expected product catalog size for initial deployment? | Product | TBD | Open |
| Q2 | What AI provider does the customer prefer (Azure OpenAI vs OpenAI)? | Architecture | TBD | Open |
| Q3 | What is the acceptable latency budget for search queries? | Product | TBD | Open |
| Q4 | Are there specific product categories that need priority optimization? | Product | TBD | Open |
| Q5 | What is the data retention policy for search analytics? | Legal | TBD | Open |
| Q6 | Should personalization be opt-in or opt-out by default? | Product | TBD | Open |
| Q7 | What languages must be supported for natural language search? | Product | TBD | Open |

### 13.3 Assumptions

| ID | Assumption | Impact if Wrong |
|----|------------|-----------------|
| A1 | Customer has Azure subscription or OpenAI API access | Cannot deploy without provider access |
| A2 | PostgreSQL supports pgvector extension in customer environment | Need alternative vector storage |
| A3 | Product descriptions are sufficient for meaningful embeddings | May need enrichment from attributes |
| A4 | Celery infrastructure is already operational | Additional setup required |
| A5 | Customer storefront can handle new GraphQL types | May need frontend coordination |
| A6 | English is primary language; multilingual is Phase 2 | Need i18n strategy sooner |
| A7 | Order history exists for co-purchase analysis | Recommendations limited initially |

### 13.4 Dependencies Table

| Dependency | Type | Owner | Status | Risk if Delayed |
|------------|------|-------|--------|-----------------|
| pgvector extension availability | Infrastructure | DevOps | Not Started | Blocks all vector operations |
| Azure OpenAI access approval | External | Customer | Not Started | Blocks AI features |
| Celery queue configuration | Infrastructure | DevOps | Existing | Minor - use default queue |
| Storefront GraphQL client update | External | Frontend Team | Not Started | Blocks user-facing features |
| Product data quality review | Data | Data Team | Not Started | Poor search quality |
| Security review completion | Process | Security | Not Started | Blocks production deploy |

---

## 14. Approval Checklist

### 14.1 Requirements Coverage

- [ ] All P0 functional requirements have implementation plan
- [ ] All P0 non-functional requirements have technical approach
- [ ] All acceptance criteria are testable
- [ ] User stories map to specific deliverables
- [ ] Out-of-scope items are clearly documented

### 14.2 Constitution Compliance

- [ ] Technology stack matches constitution requirements
- [ ] All new models extend appropriate base classes
- [ ] Error handling follows constitution pattern
- [ ] Test structure matches constitution examples
- [ ] GraphQL patterns follow existing conventions
- [ ] File structure follows existing app layout
- [ ] Celery tasks use proper decorators and patterns
- [ ] Plugin pattern extends BasePlugin correctly

### 14.3 Azure Readiness

- [ ] All required Azure services identified
- [ ] Bicep modules defined for infrastructure
- [ ] Environment variables documented
- [ ] Key Vault integration planned
- [ ] Monitoring and alerting defined
- [ ] Cost estimation completed
- [ ] Network security considered

### 14.4 Risk Assessment

- [ ] All high-impact risks have mitigations
- [ ] Open questions have owners and due dates
- [ ] Assumptions are documented and validated
- [ ] Dependencies are tracked with owners
- [ ] Fallback strategies defined for critical paths

### 14.5 Approval Signatures

| Role | Name | Date | Signature |
|------|------|------|-----------|
| Technical Lead | | | |
| Product Owner | | | |
| Architecture | | | |
| Security | | | |
| DevOps | | | |

---

## Next Steps

After this implementation plan is approved:

1. **Run `/gen-poc`** to generate the actual implementation code
2. Provision Azure infrastructure using Bicep templates
3. Begin Phase 1: Project Setup
4. Schedule weekly progress reviews

---

> **Document Status:** PENDING REVIEW
> 
> **Last Updated:** January 30, 2026
> 
> **Version:** 1.0
