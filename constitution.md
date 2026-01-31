# Saleor Technical Constitution

> Generated: January 30, 2026
> Source Repository: saleor/saleor
> Purpose: Enable external development of migration-compatible features
> **Scope:** Feature-specific for "AI-Powered Product Search & Recommendations"

---

## Table of Contents

1. [Project Identity](#1-project-identity)
2. [Technology Stack](#2-technology-stack)
3. [Dependencies](#3-dependencies)
4. [Database & Data Layer](#4-database--data-layer)
5. [API & Integration Patterns](#5-api--integration-patterns)
6. [Authentication & Authorization](#6-authentication--authorization)
7. [Infrastructure](#7-infrastructure)
8. [Coding Patterns & Conventions](#8-coding-patterns--conventions)
9. [Testing Strategy](#9-testing-strategy)
10. [CI/CD & DevOps](#10-cicd--devops)
11. [Configuration Management](#11-configuration-management)
12. [Sample Code Patterns](#12-sample-code-patterns)
13. [Migration Contract](#13-migration-contract)
14. [Interface Definitions](#14-interface-definitions)
15. [Enum Definitions](#15-enum-definitions)
16. [Model & DTO Definitions](#16-model--dto-definitions)
17. [Base Class Contracts](#17-base-class-contracts)
18. [Quick Reference](#18-quick-reference)

---

## 1. Project Identity

### Project Name
**Saleor** - A modular, high-performance, headless e-commerce platform

### Business Domain
E-commerce platform providing:
- Product catalog management with variants, attributes, and categories
- Multi-channel sales support
- Order management and fulfillment
- Payment processing
- Inventory/warehouse management
- Promotions and discounts

### Target Users
- E-commerce businesses needing a headless commerce backend
- Developers building custom storefronts
- Enterprise clients requiring multi-channel commerce

### Key Capabilities Relevant to AI Search Feature
- **Product Search**: PostgreSQL full-text search with trigram matching
- **Product Catalog**: Rich product data with attributes, variants, categories
- **User Accounts**: Customer profiles with order history
- **Order Data**: Purchase history for recommendation analysis
- **Channel System**: Multi-storefront support

### Repository Structure Overview
```
saleor/
├── account/           # User accounts, addresses, authentication
├── attribute/         # Product and page attributes
├── channel/           # Multi-channel support
├── checkout/          # Shopping cart and checkout flow
├── core/              # Base models, utilities, middleware
├── discount/          # Promotions, vouchers, gift cards
├── graphql/           # GraphQL API layer
│   ├── account/
│   ├── product/       # Product queries, mutations, types
│   ├── core/          # Base types, connections, context
│   └── ...
├── order/             # Orders, fulfillment
├── plugins/           # Plugin system for extensibility
├── product/           # Product catalog (models, search, tasks)
├── warehouse/         # Inventory management
└── webhook/           # Webhook delivery system
```

---

## 2. Technology Stack

### 2.1 Languages

| Language | Version | Purpose |
|----------|---------|---------|
| Python | 3.12.x | Primary backend language |

**Language Configuration:**
- Type hints used extensively
- `pyproject.toml` for project configuration
- `ruff` for linting and formatting

### 2.2 Frameworks & Runtimes

| Framework | Version | Purpose |
|-----------|---------|---------|
| Django | 5.2.x | Web framework |
| Graphene | <3.0 | GraphQL implementation |
| Celery | >=4.4.5,<6.0.0 | Async task processing |
| uvicorn | 0.32.x | ASGI server |

### 2.3 Build Tools

| Tool | Purpose |
|------|---------|
| uv | Package management and virtual environments |
| hatchling | Build backend |
| poe | Task runner for dev commands |

**Build Commands:**
```bash
# Start development server
poe start

# Run Celery worker
poe worker

# Run database migrations
poe migrate

# Run tests
poe test
```

---

## 3. Dependencies

### 3.1 Core Dependencies (Feature-Relevant)

| Package | Version | Purpose | License |
|---------|---------|---------|---------|
| django | ~5.2.8 | Web framework | BSD-3 |
| graphene | <3.0 | GraphQL schema | MIT |
| graphql-core | >=2.3.2,<3 | GraphQL execution | MIT |
| celery | >=4.4.5,<6.0 | Task queue | BSD-3 |
| redis | >=5.0.1,<6 | Cache/message broker | MIT |
| psycopg | >=3.2.9,<4 | PostgreSQL adapter | LGPL |
| pydantic | >=2.11.0,<3 | Data validation | MIT |

### 3.2 Search-Related Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| django.contrib.postgres | (builtin) | Full-text search, GIN indexes |

### 3.3 Testing Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| pytest | >=8.3.2,<9 | Test framework |
| pytest-django | 4.11.1 | Django test integration |
| pytest-asyncio | >=1.0.0,<2 | Async test support |
| freezegun | >=1,<2 | Time mocking |
| faker | >=26.0.0,<27.0 | Test data generation |

---

## 4. Database & Data Layer

### 4.1 Database Technology

| Component | Technology |
|-----------|------------|
| Database | PostgreSQL (>=12 recommended) |
| Extensions | `pg_trgm` (trigram matching), `btree_gin` |
| Connection | psycopg3 (async-capable) |

**Local Development Setup:**
```bash
# Default connection (from settings.py)
DATABASE_URL=postgres://saleor:saleor@localhost:5432/saleor

# Optional replica connection
DATABASE_URL_REPLICA=postgres://saleor:saleor@localhost:5432/saleor
```

### 4.2 ORM/Data Access

- **ORM**: Django ORM with custom managers
- **Migration Strategy**: Django migrations (`python manage.py makemigrations`)
- **Database Routers**: `saleor.core.db_routers.PrimaryReplicaRouter` for read replicas

### 4.3 Schema Documentation (Feature-Relevant Entities)

#### Entity: Product
```
Description: Main product entity containing catalog information
Fields:
  - id: AutoField (PK)
  - name: CharField(250) - Product display name
  - slug: SlugField(255, unique) - URL-safe identifier
  - description: JSONField (EditorJS format) - Rich text description
  - description_plaintext: TextField - Plain text for search indexing
  - search_document: TextField - Deprecated search field
  - search_vector: SearchVectorField - PostgreSQL full-text search vector
  - search_index_dirty: BooleanField - Flag for search reindexing
  - category_id: FK(Category, nullable) - Product category
  - product_type_id: FK(ProductType) - Product type definition
  - rating: FloatField(nullable) - Product rating
  - created_at: DateTimeField - Creation timestamp
  - updated_at: DateTimeField - Last update timestamp
  - metadata: JSONField - Public metadata
  - private_metadata: JSONField - Private metadata
Relationships:
  - ManyToOne: Category
  - ManyToOne: ProductType
  - OneToMany: ProductVariant (variants)
  - ManyToMany: Collection (via CollectionProduct)
  - OneToMany: ProductChannelListing (channel_listings)
```

#### Entity: ProductVariant
```
Description: Specific variant of a product (size, color, etc.)
Fields:
  - id: AutoField (PK)
  - sku: CharField(255, unique, nullable) - Stock keeping unit
  - name: CharField(255) - Variant display name
  - product_id: FK(Product) - Parent product
  - track_inventory: BooleanField - Track stock levels
  - is_preorder: BooleanField - Preorder availability
  - created_at: DateTimeField
  - updated_at: DateTimeField
  - metadata: JSONField
  - private_metadata: JSONField
Relationships:
  - ManyToOne: Product
  - OneToMany: ProductVariantChannelListing (channel_listings)
  - ManyToMany: ProductMedia (via VariantMedia)
```

#### Entity: Category
```
Description: Hierarchical product categorization (MPTT tree)
Fields:
  - id: AutoField (PK)
  - name: CharField(250)
  - slug: SlugField(255, unique)
  - description: JSONField (EditorJS)
  - description_plaintext: TextField
  - parent_id: FK(self, nullable) - Parent category
  - lft, rght, tree_id, level: MPTT fields
  - metadata: JSONField
  - private_metadata: JSONField
Relationships:
  - Self-referential (parent/children)
  - OneToMany: Product
```

#### Entity: User
```
Description: Customer and staff accounts
Fields:
  - id: AutoField (PK)
  - email: EmailField(unique)
  - first_name: CharField(256)
  - last_name: CharField(256)
  - is_staff: BooleanField
  - is_active: BooleanField
  - date_joined: DateTimeField
  - search_vector: SearchVectorField
  - number_of_orders: PositiveIntegerField - Denormalized order count
  - metadata: JSONField
  - private_metadata: JSONField
Relationships:
  - OneToMany: Order (orders)
  - ManyToMany: Address (addresses)
```

#### Entity: Order
```
Description: Customer orders
Fields:
  - id: UUIDField (PK)
  - number: IntegerField(unique) - Human-readable order number
  - user_id: FK(User, nullable)
  - user_email: EmailField
  - channel_id: FK(Channel)
  - status: CharField - Order status
  - created_at: DateTimeField
  - total_gross_amount: DecimalField
  - currency: CharField
  - metadata: JSONField
  - private_metadata: JSONField
Relationships:
  - ManyToOne: User
  - ManyToOne: Channel
  - OneToMany: OrderLine (lines)
```

#### Entity: OrderLine
```
Description: Individual line items in an order
Fields:
  - id: AutoField (PK)
  - order_id: FK(Order)
  - variant_id: FK(ProductVariant, nullable)
  - product_name: CharField - Snapshot of product name
  - variant_name: CharField - Snapshot of variant name
  - product_sku: CharField - Snapshot of SKU
  - quantity: IntegerField
  - unit_price_gross_amount: DecimalField
  - metadata: JSONField
Relationships:
  - ManyToOne: Order
  - ManyToOne: ProductVariant (nullable, can be deleted)
```

### 4.4 Data Patterns

**Repository Pattern**: Not used. Direct Django ORM access with custom managers.

**Custom Managers Example:**
```python
class ProductManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset()
    # Custom query methods
```

**Query Patterns:**
- Use `select_related()` for FK prefetching
- Use `prefetch_related()` for reverse FK and M2M
- Use `only()` / `defer()` for field selection
- Support for read replicas via `using(DATABASE_CONNECTION_REPLICA_NAME)`

**Transaction Management:**
```python
from django.db import transaction

with transaction.atomic():
    # Database operations
```

---

## 5. API & Integration Patterns

### 5.1 API Style

**Primary API**: GraphQL (single endpoint)
- Endpoint: `/graphql/`
- Playground: Available at `/graphql/` when `PLAYGROUND_ENABLED=True`

**URL Pattern:**
```
POST /graphql/
Content-Type: application/json

{
  "query": "...",
  "variables": {...}
}
```

### 5.2 Request/Response Patterns

**GraphQL Response Envelope:**
```json
{
  "data": {
    "products": {
      "edges": [
        {
          "node": {
            "id": "UHJvZHVjdDox",
            "name": "Product Name"
          }
        }
      ],
      "pageInfo": {
        "hasNextPage": true,
        "endCursor": "YXJyYXljb25uZWN0aW9uOjk="
      }
    }
  }
}
```

**GraphQL Error Response:**
```json
{
  "data": null,
  "errors": [
    {
      "message": "Product not found",
      "locations": [{"line": 2, "column": 3}],
      "path": ["product"],
      "extensions": {
        "exception": {"code": "NOT_FOUND"}
      }
    }
  ]
}
```

**Mutation Error Response:**
```json
{
  "data": {
    "productCreate": {
      "product": null,
      "errors": [
        {
          "field": "name",
          "message": "This field is required.",
          "code": "REQUIRED"
        }
      ]
    }
  }
}
```

**Pagination Pattern (Relay-style Connections):**
```graphql
query {
  products(first: 10, after: "cursor", channel: "default-channel") {
    edges {
      node {
        id
        name
      }
      cursor
    }
    pageInfo {
      hasNextPage
      hasPreviousPage
      startCursor
      endCursor
    }
    totalCount
  }
}
```

### 5.3 Product Search Query Example

```graphql
query SearchProducts($search: String!, $channel: String!, $first: Int!) {
  products(
    search: $search,
    channel: $channel,
    first: $first,
    filter: { isPublished: true }
  ) {
    edges {
      node {
        id
        name
        slug
        description
        category {
          id
          name
        }
        defaultVariant {
          id
          sku
          pricing {
            price {
              gross {
                amount
                currency
              }
            }
          }
        }
        thumbnail {
          url
          alt
        }
      }
    }
    totalCount
  }
}
```

---

## 6. Authentication & Authorization

### 6.1 Authentication Mechanism

- **Primary**: JWT (JSON Web Tokens)
- **Token Types**: Access token (short-lived), Refresh token (long-lived)
- **Header Format**: `Authorization: Bearer <token>` or `Authorization: JWT <token>`

**Token Configuration (from settings):**
```python
JWT_TTL_ACCESS = timedelta(minutes=5)      # Access token lifetime
JWT_TTL_REFRESH = timedelta(days=30)       # Refresh token lifetime
```

### 6.2 Authorization Patterns

**Permission-Based Access Control:**
```python
from saleor.permission.enums import ProductPermissions

# In GraphQL mutations/queries
class ProductCreate(ModelMutation):
    class Meta:
        permissions = (ProductPermissions.MANAGE_PRODUCTS,)
```

**Key Permissions for AI Search Feature:**
```python
class ProductPermissions(BasePermissionEnum):
    MANAGE_PRODUCTS = "product.manage_products"

class AccountPermissions(BasePermissionEnum):
    MANAGE_USERS = "account.manage_users"

class OrderPermissions(BasePermissionEnum):
    MANAGE_ORDERS = "order.manage_orders"
```

### 6.3 Mocking Auth for Development

For isolated development, authentication can be bypassed:
```python
# In tests, use fixtures
@pytest.fixture
def staff_user(db):
    return User.objects.create_user(
        email="staff@example.com",
        password="password",
        is_staff=True,
    )

# Or use API permission decorators
@pytest.fixture
def staff_api_client(staff_user):
    return ApiClient(user=staff_user)
```

---

## 7. Infrastructure

### 7.1 Cloud/Hosting

Saleor is cloud-agnostic. Common deployment targets:
- AWS (ECS, Fargate, EC2)
- Google Cloud Platform (Cloud Run, GKE)
- Azure (Container Apps, AKS)
- Kubernetes (any provider)

**Required Services:**
- PostgreSQL database
- Redis (cache + Celery broker)
- Object storage (S3, GCS, Azure Blob)

### 7.2 Container Configuration

**Dockerfile** available at repository root for container builds.

### 7.3 Environment Strategy

| Environment | Purpose |
|-------------|---------|
| Development | Local development with DEBUG=True |
| Staging | Pre-production testing |
| Production | Live environment with DEBUG=False |

**Secret Management:**
- Environment variables for all secrets
- No secrets in code or configuration files

---

## 8. Coding Patterns & Conventions

### 8.1 Architecture Patterns

**Overall Architecture**: Modular monolith with plugin system
- Django apps for domain separation
- GraphQL API layer
- Celery for async tasks
- Plugin hooks for extensibility

**Dependency Injection**: Not formal DI. Uses:
- Django's built-in request/context passing
- Plugin manager for extensible behavior
- Fixtures for testing

### 8.2 Code Organization

**Folder Structure Convention:**
```
saleor/{domain}/
├── __init__.py          # Domain enums, constants
├── models.py            # Django models
├── managers.py          # Custom model managers (optional)
├── error_codes.py       # Error code enums
├── tasks.py             # Celery tasks
├── search.py            # Search-related functions
├── utils/               # Utility functions
├── tests/
│   ├── __init__.py
│   ├── fixtures/        # Test fixtures
│   ├── test_*.py        # Test files
└── migrations/          # Database migrations
```

**GraphQL Structure:**
```
saleor/graphql/{domain}/
├── __init__.py
├── schema.py            # Query and Mutation classes
├── types/               # GraphQL types
│   ├── __init__.py
│   └── {entity}.py
├── mutations/           # Mutation classes
│   ├── __init__.py
│   └── {entity}/
├── filters/             # Filter input types
├── sorters.py           # Sorting enums
├── resolvers.py         # Resolver functions
├── dataloaders/         # DataLoader classes
└── tests/
```

### 8.3 Naming Conventions

| Element | Convention | Example |
|---------|------------|---------|
| Python files | snake_case | `product_create.py` |
| Classes | PascalCase | `ProductCreate` |
| Functions | snake_case | `resolve_products` |
| Constants | UPPER_SNAKE_CASE | `PRODUCTS_BATCH_SIZE` |
| GraphQL types | PascalCase | `ProductType` |
| GraphQL fields | camelCase | `defaultVariant` |
| Database tables | snake_case | `product_product` |
| Test files | `test_*.py` | `test_product_search.py` |
| Fixtures | snake_case | `product_list` |

### 8.4 Error Handling

**Error Code Pattern:**
```python
# In {domain}/error_codes.py
from enum import Enum

class ProductErrorCode(Enum):
    ALREADY_EXISTS = "already_exists"
    INVALID = "invalid"
    NOT_FOUND = "not_found"
    REQUIRED = "required"
    UNIQUE = "unique"
```

**GraphQL Error Type:**
```python
from graphene import ObjectType, String, Field
from .enums import ProductErrorCode

class ProductError(ObjectType):
    field = String(description="Name of a field that caused the error.")
    message = String(description="The error message.")
    code = Field(ProductErrorCode, description="The error code.")
```

**Raising Errors in Mutations:**
```python
from django.core.exceptions import ValidationError

def clean_input(cls, info, instance, data):
    if not data.get("name"):
        raise ValidationError({"name": ValidationError("This field is required.")})
```

### 8.5 Logging Patterns

**Logger Setup:**
```python
import logging

logger = logging.getLogger(__name__)

# For Celery tasks
from celery.utils.log import get_task_logger
task_logger = get_task_logger(__name__)
```

**Log Levels:**
- `DEBUG`: Detailed diagnostic information
- `INFO`: General operational events
- `WARNING`: Warning about potential issues
- `ERROR`: Error events that might still allow operation

**Structured Logging** (JSON format in production via `saleor.core.logging.JsonFormatter`)

---

---

## 9. Testing Strategy

### 9.1 Test Framework

| Tool | Version | Purpose |
|------|---------|---------|
| pytest | >=8.3.2 | Test runner |
| pytest-django | 4.11.1 | Django integration |
| pytest-asyncio | >=1.0.0 | Async test support |
| pytest-mock | >=3.6.1 | Mocking utilities |
| freezegun | >=1,<2 | Time freezing |
| faker | >=26.0.0 | Test data generation |

### 9.2 Test Patterns

**Test File Organization:**
```
saleor/{domain}/tests/
├── __init__.py
├── fixtures/           # Domain-specific fixtures
│   ├── __init__.py
│   └── {entity}.py
├── test_{feature}.py   # Feature tests
└── test_{entity}.py    # Entity-specific tests
```

**Test Structure (Given/When/Then):**
```python
def test_update_products_search_vector(product_list):
    # given
    for product in product_list:
        product.search_vector = None
    Product.objects.bulk_update(product_list, ["search_vector"])

    # when
    update_products_search_vector(Product.objects.all().values_list("id", flat=True))

    # then
    for product in product_list:
        product.refresh_from_db()
        assert product.search_vector
```

**Fixture Pattern:**
```python
import pytest
from decimal import Decimal

@pytest.fixture
def product(product_type, category, warehouse, channel_USD, default_tax_class):
    product = Product.objects.create(
        name="Test product",
        slug="test-product-11",
        product_type=product_type,
        category=category,
        tax_class=default_tax_class,
    )
    ProductChannelListing.objects.create(
        product=product,
        channel=channel_USD,
        is_published=True,
        discounted_price_amount="10.00",
        currency=channel_USD.currency_code,
        visible_in_listings=True,
    )
    return product

@pytest.fixture
def product_list(product_type, category, channel_USD):
    products = Product.objects.bulk_create([
        Product(name=f"Product {i}", slug=f"product-{i}", 
                product_type=product_type, category=category)
        for i in range(5)
    ])
    return products
```

**GraphQL Test Pattern:**
```python
PRODUCT_QUERY = """
    query Product($id: ID!, $channel: String) {
        product(id: $id, channel: $channel) {
            id
            name
            slug
        }
    }
"""

def test_product_query(staff_api_client, product, channel_USD):
    # given
    product_id = graphene.Node.to_global_id("Product", product.id)
    variables = {"id": product_id, "channel": channel_USD.slug}

    # when
    response = staff_api_client.post_graphql(PRODUCT_QUERY, variables)
    content = get_graphql_content(response)

    # then
    data = content["data"]["product"]
    assert data["name"] == product.name
    assert data["slug"] == product.slug
```

### 9.3 Test Requirements

**Running Tests:**
```bash
# Run all tests with database reuse
pytest --reuse-db

# Run specific test file
pytest saleor/product/tests/test_product_search.py --reuse-db

# Run with coverage
pytest --cov=saleor --reuse-db
```

**Test Databases:**
- Tests use both `default` and `replica` database connections
- `--reuse-db` flag speeds up test runs by reusing the test database

**Mocking/Stubbing:**
- Prefer fixtures over mocking
- Use `pytest-mock` for external service mocks
- Use `freezegun` for time-dependent tests

---

## 10. CI/CD & DevOps

### 10.1 Pipeline Configuration

**CI/CD Platform:** GitHub Actions

**Key Pipeline Stages:**
1. **Lint**: Code style checks with `ruff`
2. **Type Check**: Static type analysis with `mypy`
3. **Test**: Run pytest suite
4. **Build**: Docker image build

### 10.2 Quality Gates

**Pre-commit Hooks:**
```yaml
# .pre-commit-config.yaml checks
- ruff (linting)
- ruff-format (formatting)
- mypy (type checking)
```

**Required Checks Before Merge:**
- All tests pass
- No linting errors
- Type checks pass
- Code review approval

**Linting Rules (ruff):**
```toml
[tool.ruff.lint]
select = [
  "ASYNC",  # Async patterns
  "B",      # Bugbear
  "C4",     # Comprehensions
  "D",      # Docstrings
  "E",      # PEP8 errors
  "F",      # Pyflakes
  "I",      # Import sorting
  "PT",     # Pytest style
  "UP",     # Python upgrade
  # ... more rules
]
```

---

## 11. Configuration Management

### 11.1 Environment Variables

**Core Configuration:**
```bash
# Database
DATABASE_URL=postgres://user:pass@host:5432/saleor
DATABASE_URL_REPLICA=postgres://user:pass@host:5432/saleor  # Optional

# Cache & Celery
REDIS_URL=redis://localhost:6379/0
CELERY_BROKER_URL=redis://localhost:6379/1

# Security
SECRET_KEY=your-secret-key
DEBUG=False
ALLOWED_HOSTS=api.example.com

# JWT
JWT_TTL_ACCESS=300           # seconds (5 minutes)
JWT_TTL_REFRESH=2592000      # seconds (30 days)

# Search Configuration
BEAT_UPDATE_SEARCH_FREQUENCY=20 seconds  # Search vector update frequency
```

**Feature-Specific Settings:**
```python
# From settings.py - Search related
PRODUCT_MAX_INDEXED_ATTRIBUTES = 1000
PRODUCT_MAX_INDEXED_ATTRIBUTE_VALUES = 100
PRODUCT_MAX_INDEXED_VARIANTS = 1000
INDEX_MAXIMUM_EXPR_COUNT = 4000
```

### 11.2 Configuration File Format

**Primary Configuration:** `saleor/settings.py`

**Pattern for Environment Variables:**
```python
import os
from pytimeparse import parse

def get_bool_from_env(name, default_value):
    value = os.environ.get(name)
    if value is None:
        return default_value
    return value.lower() in ("true", "1")

def get_list(text):
    return [item.strip() for item in text.split(",") if item]

# Usage
DEBUG = get_bool_from_env("DEBUG", True)
ALLOWED_HOSTS = get_list(os.environ.get("ALLOWED_HOSTS", "localhost,127.0.0.1"))
CACHE_TIMEOUT = parse(os.environ.get("CACHE_TIMEOUT", "7 days"))
```

### 11.3 Channel System

Saleor uses a **channel** system for multi-storefront support:
```python
# Each product listing is channel-specific
DEFAULT_CHANNEL_SLUG = os.environ.get("DEFAULT_CHANNEL_SLUG", "default-channel")
```

---

## 12. Sample Code Patterns

### 12.1 Search Implementation Pattern

```python
# saleor/product/search.py - Complete search implementation
from collections import defaultdict
from collections.abc import Iterable
from typing import TYPE_CHECKING

from django.conf import settings
from django.contrib.postgres.search import SearchQuery, SearchRank
from django.db.models import F, Q, Value, prefetch_related_objects

from ..attribute.models import AssignedProductAttributeValue, AttributeValue
from ..core.postgres import FlatConcatSearchVector, NoValidationSearchVector
from ..page.models import Page
from ..product.models import Product

if TYPE_CHECKING:
    from django.db.models import QuerySet

PRODUCT_SEARCH_FIELDS = ["name", "description_plaintext"]
PRODUCT_FIELDS_TO_PREFETCH = [
    "variants__attributes__values",
    "variants__attributes__assignment__attribute",
    "attributevalues__value",
    "product_type__attributeproduct__attribute",
]

PRODUCTS_BATCH_SIZE = 100


def update_products_search_vector(product_ids: Iterable[int]):
    """Update search vectors for given product IDs."""
    db_conn = settings.DATABASE_CONNECTION_REPLICA_NAME
    product_ids = list(product_ids)
    products = Product.objects.using(db_conn).filter(pk__in=product_ids).order_by("pk")
    
    for product_batch in _batch_queryset(products, PRODUCTS_BATCH_SIZE):
        products_batch = list(Product.objects.using(db_conn).filter(id__in=product_batch))
        _prep_product_search_vector_index(products_batch)


def _prep_product_search_vector_index(products, page_id_to_title_map=None):
    """Prepare and save search vectors for products."""
    prefetch_related_objects(products, *PRODUCT_FIELDS_TO_PREFETCH)

    for product in products:
        product.search_vector = FlatConcatSearchVector(
            *prepare_product_search_vector_value(
                product,
                already_prefetched=True,
                page_id_to_title_map=page_id_to_title_map,
            )
        )
        product.search_index_dirty = False

    Product.objects.bulk_update(
        products, ["search_vector", "updated_at", "search_index_dirty"]
    )


def prepare_product_search_vector_value(
    product: "Product",
    *,
    already_prefetched=False,
    page_id_to_title_map: dict[int, str] | None = None,
) -> list[NoValidationSearchVector]:
    """Generate search vector components for a product."""
    if not already_prefetched:
        prefetch_related_objects([product], *PRODUCT_FIELDS_TO_PREFETCH)

    search_vectors = [
        NoValidationSearchVector(Value(product.name), config="simple", weight="A"),
        NoValidationSearchVector(
            Value(product.description_plaintext), config="simple", weight="C"
        ),
        *generate_attributes_search_vector_value(product, page_id_to_title_map=page_id_to_title_map),
        *generate_variants_search_vector_value(product),
    ]
    return search_vectors


def search_products(qs: "QuerySet", value: str) -> "QuerySet":
    """Filter and rank products by search query."""
    if value:
        query = SearchQuery(value, search_type="websearch", config="simple")
        lookup = Q(search_vector=query)
        qs = qs.filter(lookup).annotate(
            search_rank=SearchRank(F("search_vector"), query)
        )
    return qs
```

### 12.2 GraphQL Query Pattern

```python
# saleor/graphql/product/schema.py - Product queries implementation
import graphene
from promise import Promise

from ...permission.utils import has_one_of_permissions
from ...product import models
from ...product.models import ALL_PRODUCTS_PERMISSIONS
from ...product.search import search_products
from ..channel.utils import get_default_channel_slug_or_graphql_error
from ..core import ResolveInfo
from ..core.connection import create_connection_slice, filter_connection_queryset
from ..core.context import ChannelContext, ChannelQsContext
from ..core.fields import FilterConnectionField
from ..core.tracing import traced_resolver
from ..utils import get_user_or_app_from_context
from .filters.product import ProductFilterInput, ProductWhereInput
from .resolvers import resolve_products
from .sorters import ProductOrder
from .types import Product, ProductCountableConnection


class ProductQueries(graphene.ObjectType):
    products = FilterConnectionField(
        ProductCountableConnection,
        filter=ProductFilterInput(description="Filtering options for products."),
        where=ProductWhereInput(description="Where filtering options for products."),
        sort_by=ProductOrder(description="Sort products."),
        search=graphene.String(description="Search products."),
        channel=graphene.String(
            description="Slug of a channel for which the data should be returned."
        ),
        description="List of the shop's products.",
    )

    @staticmethod
    @traced_resolver
    def resolve_products(_root, info: ResolveInfo, *, channel=None, **kwargs):
        """Resolve products query with optional search."""
        search = kwargs.get("search")

        requestor = get_user_or_app_from_context(info.context)
        has_required_permissions = has_one_of_permissions(
            requestor, ALL_PRODUCTS_PERMISSIONS
        )
        
        # Get default channel if not specified and user lacks permissions
        if channel is None and not has_required_permissions:
            channel = get_default_channel_slug_or_graphql_error(
                allow_replica=info.context.allow_replica
            )

        def _resolve_products(channel_obj):
            qs = resolve_products(info, requestor, channel_obj, limited_channel_access=bool(channel))
            
            # Apply search if provided
            if search:
                qs = ChannelQsContext(
                    qs=search_products(qs.qs, search), channel_slug=channel
                )
            
            kwargs["channel"] = channel
            qs = filter_connection_queryset(
                qs, kwargs, allow_replica=info.context.allow_replica
            )
            return create_connection_slice(qs, info, kwargs, ProductCountableConnection)

        if channel:
            from ..channel.dataloaders.by_self import ChannelBySlugLoader
            return (
                ChannelBySlugLoader(info.context)
                .load(str(channel))
                .then(_resolve_products)
            )
        return _resolve_products(None)
```

### 12.3 Celery Task Pattern

```python
# saleor/product/tasks.py - Background task implementation
import logging
from collections.abc import Iterable

from celery.utils.log import get_task_logger
from django.conf import settings
from django.db import transaction

from ..celeryconf import app
from ..core.db.connection import allow_writer
from .lock_objects import product_qs_select_for_update
from .models import Product
from .search import update_products_search_vector

logger = logging.getLogger(__name__)
task_logger = get_task_logger(f"{__name__}.celery")

PRODUCTS_BATCH_SIZE = 300


@app.task
@allow_writer()
def mark_products_search_vector_as_dirty(product_ids: list[int]):
    """Mark products as needing search index updates."""
    if not product_ids:
        return
    with transaction.atomic():
        ids = product_qs_select_for_update().filter(pk__in=product_ids).values("id")
        Product.objects.filter(id__in=ids).update(search_index_dirty=True)


@app.task(
    queue=settings.UPDATE_SEARCH_VECTOR_INDEX_QUEUE_NAME,
    expires=settings.BEAT_UPDATE_SEARCH_EXPIRE_AFTER_SEC,
)
def update_products_search_vector_task():
    """Periodic task to update product search vectors."""
    products = (
        Product.objects.using(settings.DATABASE_CONNECTION_REPLICA_NAME)
        .filter(search_index_dirty=True)
        .order_by("updated_at")[:PRODUCTS_BATCH_SIZE]
        .values_list("id", flat=True)
    )
    with allow_writer():
        update_products_search_vector(products)
```

---

## 13. Migration Contract

### 13.1 What Must Match Exactly

**API Patterns:**
- GraphQL query/mutation names and signatures
- Field names in GraphQL types (camelCase)
- Error code enums and their values
- Pagination structure (Relay connections)

**Model Patterns:**
- Field names and types in Django models
- Relationship definitions (FK, M2M)
- Manager method signatures

**File Structure:**
- Test files must be in `tests/` subdirectories
- Fixtures must use `@pytest.fixture` decorator
- GraphQL types in `graphql/{domain}/types/`

**Error Response Format:**
```python
class ProductError(ObjectType):
    field = String()
    message = String()
    code = Field(ProductErrorCode)
```

### 13.2 What Will Be Replaced During Migration

**Database Layer:**
- Connection strings (use environment variables)
- Database-specific optimizations may be adjusted

**External Services:**
- AI/ML service integrations (will use customer's AI provider)
- Vector database connections (if using embeddings)

**Authentication:**
- JWT configuration may differ
- Permission mappings may need adjustment

**Configuration:**
- Environment variables
- Celery broker/backend URLs
- Cache configuration

### 13.3 What Can Differ

**Test Data:**
- Fixture data values
- Test database content

**Development Tooling:**
- IDE configuration
- Local development scripts

**Documentation:**
- Inline comments
- README formatting

### 13.4 Required Base Classes to Extend

For AI Search & Recommendations feature:

1. **ModelWithMetadata** (Section 17.1)
   - For any new models needing metadata storage

2. **BasePlugin** (Section 17.2)
   - For AI service integration plugins

3. **BaseMutation / ModelMutation** (Section 17.3)
   - For GraphQL mutations

### 13.5 Required Interfaces to Implement

1. **Search Function Signature** (Section 14.1)
2. **DataLoader Pattern** (Section 14.2)
3. **Task Decorator Pattern** (Section 14.3)

---

## 14. Interface Definitions

### 14.1 Search Function Interface

```python
from typing import TYPE_CHECKING
from collections.abc import Iterable

if TYPE_CHECKING:
    from django.db.models import QuerySet

def search_products(qs: "QuerySet", value: str) -> "QuerySet":
    """
    Filter and rank products by search query.
    
    Args:
        qs: Base queryset of Product model
        value: Search query string
        
    Returns:
        Filtered and annotated queryset with search_rank field
    """
    ...

def update_products_search_vector(product_ids: Iterable[int]) -> None:
    """
    Update search vectors for given product IDs.
    
    Args:
        product_ids: Iterable of product primary keys to update
    """
    ...
```

### 14.2 DataLoader Interface

```python
from collections.abc import Iterable
from promise import Promise
from promise.dataloader import DataLoader

class BaseDataLoader(DataLoader):
    """Base class for GraphQL DataLoaders."""
    
    context_key: str  # Unique key for caching in context
    
    def __init__(self, context):
        self.context = context
        self.database_connection_name = self._get_connection_name()
        super().__init__()
    
    def _get_connection_name(self) -> str:
        """Get database connection name based on context."""
        ...
    
    def batch_load_fn(self, keys: Iterable) -> Promise:
        """
        Load batch of items by keys.
        
        Args:
            keys: Iterable of primary keys or identifiers
            
        Returns:
            Promise resolving to list of items in same order as keys
        """
        raise NotImplementedError
```

### 14.3 Celery Task Interface

```python
from celery import Task
from saleor.celeryconf import app

@app.task(
    bind=True,
    queue=None,  # Optional: specific queue name
    expires=None,  # Optional: task expiration in seconds
)
def task_name(self: Task, *args, **kwargs):
    """
    Celery task function.
    
    Use @allow_writer() decorator if writing to database.
    Use task_logger for logging within tasks.
    """
    ...
```

### 14.4 GraphQL Resolver Interface

```python
from typing import TYPE_CHECKING
import graphene

if TYPE_CHECKING:
    from ..core import ResolveInfo

@staticmethod
def resolve_field_name(
    root,
    info: "ResolveInfo",
    *,
    # Named arguments for GraphQL arguments
    channel: str | None = None,
    **kwargs
):
    """
    GraphQL field resolver.
    
    Args:
        root: Parent object (or None for root queries)
        info: GraphQL resolve info with context
        channel: Optional channel slug
        **kwargs: Additional GraphQL arguments
        
    Returns:
        Resolved value or Promise
    """
    ...
```

### 14.5 Plugin Method Interface

```python
from typing import TYPE_CHECKING, Any
from collections.abc import Callable

if TYPE_CHECKING:
    from ..product.models import Product

class PluginInterface:
    """Interface for plugin methods relevant to search/recommendations."""
    
    # Called when a product is created
    product_created: Callable[["Product", Any], None]
    
    # Called when a product is updated  
    product_updated: Callable[["Product", Any], None]
    
    # Called when a product is deleted
    product_deleted: Callable[["Product", Any], None]

---

## 15. Enum Definitions

### 15.1 ProductErrorCode

```python
from enum import Enum

class ProductErrorCode(Enum):
    """Error codes for product-related operations."""
    ALREADY_EXISTS = "already_exists"
    ATTRIBUTE_ALREADY_ASSIGNED = "attribute_already_assigned"
    ATTRIBUTE_CANNOT_BE_ASSIGNED = "attribute_cannot_be_assigned"
    ATTRIBUTE_VARIANTS_DISABLED = "attribute_variants_disabled"
    MEDIA_ALREADY_ASSIGNED = "media_already_assigned"
    DUPLICATED_INPUT_ITEM = "duplicated_input_item"
    GRAPHQL_ERROR = "graphql_error"
    INVALID = "invalid"
    INVALID_PRICE = "invalid_price"
    PRODUCT_WITHOUT_CATEGORY = "product_without_category"
    NOT_PRODUCTS_IMAGE = "not_products_image"
    NOT_PRODUCTS_VARIANT = "not_products_variant"
    NOT_FOUND = "not_found"
    REQUIRED = "required"
    UNIQUE = "unique"
    VARIANT_NO_DIGITAL_CONTENT = "variant_no_digital_content"
    CANNOT_MANAGE_PRODUCT_WITHOUT_VARIANT = "cannot_manage_product_without_variant"
    PRODUCT_NOT_ASSIGNED_TO_CHANNEL = "product_not_assigned_to_channel"
    UNSUPPORTED_MEDIA_PROVIDER = "unsupported_media_provider"
    PREORDER_VARIANT_CANNOT_BE_DEACTIVATED = "preorder_variant_cannot_be_deactivated"
    INVALID_FILE_TYPE = "invalid_file_type"
    UNSUPPORTED_MIME_TYPE = "unsupported_mime_type"
```

### 15.2 ProductTypeKind

```python
class ProductTypeKind:
    """Defines the kind of product type."""
    NORMAL = "normal"
    GIFT_CARD = "gift_card"
    
    CHOICES = [
        (NORMAL, "A standard product type."),
        (GIFT_CARD, "A gift card product type."),
    ]
```

### 15.3 ProductMediaTypes

```python
class ProductMediaTypes:
    """Types of product media."""
    IMAGE = "IMAGE"
    VIDEO = "VIDEO"
    
    CHOICES = [
        (IMAGE, "An uploaded image or an URL to an image"),
        (VIDEO, "A URL to an external video"),
    ]
```

### 15.4 AttributeType

```python
class AttributeType:
    """Types of attributes based on where they are used."""
    PRODUCT_TYPE = "product-type"
    PAGE_TYPE = "page-type"
    
    CHOICES = [
        (PRODUCT_TYPE, "Attributes associated with product types."),
        (PAGE_TYPE, "Attributes associated with page types."),
    ]
```

### 15.5 AttributeInputType

```python
class AttributeInputType:
    """Input types for attribute values."""
    DROPDOWN = "dropdown"
    MULTISELECT = "multiselect"
    FILE = "file"
    REFERENCE = "reference"
    NUMERIC = "numeric"
    RICH_TEXT = "rich-text"
    PLAIN_TEXT = "plain-text"
    SWATCH = "swatch"
    BOOLEAN = "boolean"
    DATE = "date"
    DATE_TIME = "date-time"
    
    CHOICES = [
        (DROPDOWN, "Dropdown"),
        (MULTISELECT, "Multi Select"),
        (FILE, "File"),
        (REFERENCE, "Reference"),
        (NUMERIC, "Numeric"),
        (RICH_TEXT, "Rich Text"),
        (PLAIN_TEXT, "Plain Text"),
        (SWATCH, "Swatch"),
        (BOOLEAN, "Boolean"),
        (DATE, "Date"),
        (DATE_TIME, "Date Time"),
    ]
    
    # Types that have unique values per product/variant
    TYPES_WITH_UNIQUE_VALUES = [
        FILE,
        REFERENCE,
        RICH_TEXT,
        PLAIN_TEXT,
        NUMERIC,
        DATE,
        DATE_TIME,
    ]
```

### 15.6 AttributeEntityType

```python
class AttributeEntityType:
    """Entity types that can be referenced by attributes."""
    PAGE = "PAGE"
    PRODUCT = "PRODUCT"
    PRODUCT_VARIANT = "PRODUCT_VARIANT"
    
    CHOICES = [
        (PAGE, "Page"),
        (PRODUCT, "Product"),
        (PRODUCT_VARIANT, "Product Variant"),
    ]
```

### 15.7 OrderStatus

```python
class OrderStatus:
    """Status values for orders."""
    DRAFT = "draft"
    UNCONFIRMED = "unconfirmed"
    UNFULFILLED = "unfulfilled"
    PARTIALLY_FULFILLED = "partially_fulfilled"
    PARTIALLY_RETURNED = "partially_returned"
    RETURNED = "returned"
    FULFILLED = "fulfilled"
    CANCELED = "canceled"
    EXPIRED = "expired"
    
    CHOICES = [
        (DRAFT, "Draft"),
        (UNCONFIRMED, "Unconfirmed"),
        (UNFULFILLED, "Unfulfilled"),
        (PARTIALLY_FULFILLED, "Partially fulfilled"),
        (PARTIALLY_RETURNED, "Partially returned"),
        (RETURNED, "Returned"),
        (FULFILLED, "Fulfilled"),
        (CANCELED, "Canceled"),
        (EXPIRED, "Expired"),
    ]
```

### 15.8 JobStatus

```python
class JobStatus:
    """Status values for background jobs."""
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"
    DELETED = "deleted"
    
    CHOICES = [
        (PENDING, "Pending"),
        (SUCCESS, "Success"),
        (FAILED, "Failed"),
        (DELETED, "Deleted"),
    ]
```

### 15.9 Permission Enums (Feature-Relevant)

```python
from enum import Enum

class BasePermissionEnum(Enum):
    """Base class for permission enums."""
    
    @property
    def codename(self):
        return self.value.split(".")[1]

class ProductPermissions(BasePermissionEnum):
    MANAGE_PRODUCTS = "product.manage_products"

class AccountPermissions(BasePermissionEnum):
    MANAGE_USERS = "account.manage_users"
    MANAGE_STAFF = "account.manage_staff"
    IMPERSONATE_USER = "account.impersonate_user"

class OrderPermissions(BasePermissionEnum):
    MANAGE_ORDERS = "order.manage_orders"

class DiscountPermissions(BasePermissionEnum):
    MANAGE_DISCOUNTS = "discount.manage_discounts"
```

---

## 16. Model & DTO Definitions

### 16.1 Product Model

```python
from django.contrib.postgres.indexes import GinIndex
from django.contrib.postgres.search import SearchVectorField
from django.db import models
from django.db.models import TextField

class Product(SeoModel, ModelWithMetadata, ModelWithExternalReference):
    """Main product entity in the catalog."""
    
    product_type = models.ForeignKey(
        "ProductType", 
        related_name="products", 
        on_delete=models.CASCADE
    )
    name = models.CharField(max_length=250)
    slug = models.SlugField(max_length=255, unique=True, allow_unicode=True)
    description = SanitizedJSONField(blank=True, null=True)  # EditorJS format
    description_plaintext = TextField(blank=True)
    
    # Search fields
    search_document = models.TextField(blank=True, default="")  # Deprecated
    search_vector = SearchVectorField(blank=True, null=True)
    search_index_dirty = models.BooleanField(default=False, db_index=True)
    
    category = models.ForeignKey(
        "Category",
        related_name="products",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)
    weight = MeasurementField(measurement=Weight, blank=True, null=True)
    default_variant = models.OneToOneField(
        "ProductVariant",
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    rating = models.FloatField(null=True, blank=True)
    tax_class = models.ForeignKey(
        "tax.TaxClass",
        related_name="products",
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
    )
    
    # From ModelWithMetadata
    metadata = JSONField(blank=True, db_default={}, default=dict)
    private_metadata = JSONField(blank=True, db_default={}, default=dict)
    
    # From ModelWithExternalReference
    external_reference = models.CharField(max_length=250, unique=True, blank=True, null=True)

    class Meta:
        app_label = "product"
        ordering = ("slug",)
        indexes = [
            GinIndex(name="product_search_gin", fields=["search_document"], opclasses=["gin_trgm_ops"]),
            GinIndex(name="product_tsearch", fields=["search_vector"]),
            GinIndex(name="product_gin", fields=["name", "slug"], opclasses=["gin_trgm_ops"] * 2),
        ]
```

### 16.2 ProductVariant Model

```python
class ProductVariant(SortableModel, ModelWithMetadata, ModelWithExternalReference):
    """Specific variant of a product."""
    
    sku = models.CharField(max_length=255, unique=True, null=True, blank=True)
    name = models.CharField(max_length=255, blank=True)
    product = models.ForeignKey(
        "Product", 
        related_name="variants", 
        on_delete=models.CASCADE
    )
    media = models.ManyToManyField(
        "ProductMedia", 
        through="VariantMedia"
    )
    track_inventory = models.BooleanField(default=True)
    is_preorder = models.BooleanField(default=False)
    preorder_end_date = models.DateTimeField(null=True, blank=True)
    preorder_global_threshold = models.IntegerField(blank=True, null=True)
    quantity_limit_per_customer = models.IntegerField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)
    weight = MeasurementField(measurement=Weight, blank=True, null=True)
    
    # From SortableModel
    sort_order = models.IntegerField(editable=False, db_index=True, null=True)
    
    # Inherited from ModelWithMetadata and ModelWithExternalReference

    class Meta:
        ordering = ("sort_order", "sku")
        indexes = [
            GinIndex(name="variant_gin", fields=["name", "sku"], opclasses=["gin_trgm_ops"] * 2),
        ]
```

### 16.3 Category Model

```python
from mptt.models import MPTTModel

class Category(ModelWithMetadata, MPTTModel, SeoModel):
    """Hierarchical product category using MPTT."""
    
    name = models.CharField(max_length=250)
    slug = models.SlugField(max_length=255, unique=True, allow_unicode=True)
    description = SanitizedJSONField(blank=True, null=True)
    description_plaintext = TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True, blank=True, null=True)
    parent = models.ForeignKey(
        "self", 
        null=True, 
        blank=True, 
        related_name="children", 
        on_delete=models.CASCADE
    )
    background_image = models.ImageField(upload_to="category-backgrounds", blank=True, null=True)
    background_image_alt = models.CharField(max_length=128, blank=True)
    
    # MPTT fields (auto-managed)
    # lft, rght, tree_id, level

    class Meta:
        indexes = [
            GinIndex(
                name="category_search_name_slug_gin",
                fields=["name", "slug", "description_plaintext"],
                opclasses=["gin_trgm_ops"] * 3,
            ),
        ]
```

### 16.4 ProductChannelListing Model

```python
class ProductChannelListing(PublishableModel):
    """Product availability and pricing per channel."""
    
    product = models.ForeignKey(
        "Product",
        related_name="channel_listings",
        on_delete=models.CASCADE,
    )
    channel = models.ForeignKey(
        "channel.Channel",
        related_name="product_listings",
        on_delete=models.CASCADE,
    )
    visible_in_listings = models.BooleanField(default=False)
    available_for_purchase_at = models.DateTimeField(blank=True, null=True)
    currency = models.CharField(max_length=3)
    discounted_price_amount = models.DecimalField(
        max_digits=12, decimal_places=3, blank=True, null=True
    )
    discounted_price_dirty = models.BooleanField(default=False)
    
    # From PublishableModel
    published_at = models.DateTimeField(blank=True, null=True)
    is_published = models.BooleanField(default=False)

    class Meta:
        unique_together = [["product", "channel"]]
```

### 16.5 User Model

```python
from django.contrib.auth.base_user import AbstractBaseUser

class User(PermissionsMixin, ModelWithMetadata, AbstractBaseUser, ModelWithExternalReference):
    """Customer and staff user accounts."""
    
    email = models.EmailField(unique=True)
    first_name = models.CharField(max_length=256, blank=True)
    last_name = models.CharField(max_length=256, blank=True)
    addresses = models.ManyToManyField("Address", blank=True, related_name="user_addresses")
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    is_confirmed = models.BooleanField(default=True)
    note = models.TextField(null=True, blank=True)
    date_joined = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)
    default_shipping_address = models.ForeignKey(
        "Address", related_name="+", null=True, blank=True, on_delete=models.SET_NULL
    )
    default_billing_address = models.ForeignKey(
        "Address", related_name="+", null=True, blank=True, on_delete=models.SET_NULL
    )
    avatar = models.ImageField(upload_to="user-avatars", blank=True, null=True)
    language_code = models.CharField(max_length=35, default="en")
    search_vector = SearchVectorField(blank=True, null=True)
    uuid = models.UUIDField(default=uuid4, unique=True)
    number_of_orders = models.PositiveIntegerField(default=0, db_default=0)
    
    USERNAME_FIELD = "email"

    class Meta:
        ordering = ("email",)
```

### 16.6 Order Model

```python
from uuid import uuid4

class Order(ModelWithMetadata, ModelWithExternalReference):
    """Customer order."""
    
    id = models.UUIDField(primary_key=True, editable=False, unique=True, default=uuid4)
    number = models.IntegerField(unique=True, editable=False)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True, editable=False, db_index=True)
    status = models.CharField(max_length=32, default="unfulfilled")
    user = models.ForeignKey(
        "account.User",
        blank=True,
        null=True,
        related_name="orders",
        on_delete=models.SET_NULL,
    )
    user_email = models.EmailField(blank=True, default="")
    language_code = models.CharField(max_length=35, default="en")
    channel = models.ForeignKey(
        "channel.Channel",
        related_name="orders",
        on_delete=models.PROTECT,
    )
    currency = models.CharField(max_length=3)
    
    # Pricing fields
    total_net_amount = models.DecimalField(max_digits=12, decimal_places=3, default=0)
    total_gross_amount = models.DecimalField(max_digits=12, decimal_places=3, default=0)
    subtotal_net_amount = models.DecimalField(max_digits=12, decimal_places=3, default=0)
    subtotal_gross_amount = models.DecimalField(max_digits=12, decimal_places=3, default=0)
    
    # Shipping
    shipping_address = models.ForeignKey(
        "account.Address", related_name="+", null=True, on_delete=models.SET_NULL
    )
    billing_address = models.ForeignKey(
        "account.Address", related_name="+", null=True, on_delete=models.SET_NULL
    )
    
    customer_note = models.TextField(blank=True, default="")
    
    class Meta:
        ordering = ("-number",)
```

### 16.7 OrderLine Model

```python
class OrderLine(ModelWithMetadata):
    """Individual line item in an order."""
    
    order = models.ForeignKey(
        "Order",
        related_name="lines",
        editable=False,
        on_delete=models.CASCADE,
    )
    variant = models.ForeignKey(
        "product.ProductVariant",
        related_name="order_lines",
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
    )
    # Snapshot fields (preserved even if product is deleted)
    product_name = models.CharField(max_length=386)
    variant_name = models.CharField(max_length=255, default="", blank=True)
    product_sku = models.CharField(max_length=255, null=True, blank=True)
    product_variant_id = models.CharField(max_length=255, null=True, blank=True)
    
    quantity = models.IntegerField()
    quantity_fulfilled = models.IntegerField(default=0)
    
    # Pricing
    currency = models.CharField(max_length=3)
    unit_price_net_amount = models.DecimalField(max_digits=12, decimal_places=3)
    unit_price_gross_amount = models.DecimalField(max_digits=12, decimal_places=3)
    total_price_net_amount = models.DecimalField(max_digits=12, decimal_places=3)
    total_price_gross_amount = models.DecimalField(max_digits=12, decimal_places=3)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("created_at", "id")
```

### 16.8 Attribute Model

```python
class Attribute(ModelWithMetadata, ModelWithExternalReference):
    """Product or page attribute definition."""
    
    slug = models.SlugField(max_length=250, unique=True, allow_unicode=True)
    name = models.CharField(max_length=255)
    type = models.CharField(max_length=50)  # AttributeType choices
    input_type = models.CharField(max_length=50, default="dropdown")  # AttributeInputType
    entity_type = models.CharField(max_length=50, blank=True, null=True)  # AttributeEntityType
    
    # Product type relationships
    product_types = models.ManyToManyField(
        "product.ProductType",
        blank=True,
        related_name="product_attributes",
        through="AttributeProduct",
    )
    product_variant_types = models.ManyToManyField(
        "product.ProductType",
        blank=True,
        related_name="variant_attributes",
        through="AttributeVariant",
    )
    
    unit = models.CharField(max_length=100, blank=True, null=True)
    value_required = models.BooleanField(default=False, blank=True)
    is_variant_only = models.BooleanField(default=False, blank=True)
    visible_in_storefront = models.BooleanField(default=True, blank=True)
    filterable_in_storefront = models.BooleanField(default=False, blank=True)
    filterable_in_dashboard = models.BooleanField(default=False, blank=True)
    storefront_search_position = models.IntegerField(default=0, blank=True)

    class Meta:
        ordering = ("storefront_search_position", "slug")
```

### 16.9 AttributeValue Model

```python
class AttributeValue(ModelWithExternalReference):
    """Possible value for an attribute."""
    
    name = models.CharField(max_length=250)
    value = models.CharField(max_length=255, blank=True, default="")  # Hex color or custom value
    slug = models.SlugField(max_length=255, allow_unicode=True)
    file_url = models.URLField(null=True, blank=True)
    content_type = models.CharField(max_length=50, null=True, blank=True)
    attribute = models.ForeignKey(
        "Attribute", 
        related_name="values", 
        on_delete=models.CASCADE
    )
    rich_text = SanitizedJSONField(blank=True, null=True)
    plain_text = models.TextField(blank=True, null=True)
    boolean = models.BooleanField(blank=True, null=True)
    date_time = models.DateTimeField(blank=True, null=True)
    numeric = models.FloatField(null=True, blank=True)
    
    # Reference fields for different entity types
    reference_product = models.ForeignKey(
        "product.Product", on_delete=models.CASCADE, null=True, blank=True
    )
    reference_variant = models.ForeignKey(
        "product.ProductVariant", on_delete=models.CASCADE, null=True, blank=True
    )
    reference_page = models.ForeignKey(
        "page.Page", on_delete=models.CASCADE, null=True, blank=True
    )
    
    sort_order = models.IntegerField(editable=False, db_index=True, null=True)

    class Meta:
        ordering = ("sort_order", "pk")
        unique_together = ("slug", "attribute")
```

---

## 17. Base Class Contracts

### 17.1 ModelWithMetadata

```python
from django.contrib.postgres.indexes import GinIndex, PostgresIndex
from django.db import models
from django.db.models import JSONField
from typing import Any

class ModelWithMetadata(models.Model):
    """Abstract base class providing metadata storage capabilities."""
    
    private_metadata = JSONField(
        blank=True, 
        db_default={}, 
        default=dict,
    )
    metadata = JSONField(
        blank=True, 
        db_default={}, 
        default=dict,
    )

    class Meta:
        indexes: list[PostgresIndex] = [
            GinIndex(fields=["private_metadata"], name="%(class)s_p_meta_idx"),
            GinIndex(fields=["metadata"], name="%(class)s_meta_idx"),
        ]
        abstract = True

    def get_value_from_private_metadata(self, key: str, default: Any = None) -> Any:
        """Get a value from private metadata by key."""
        return self.private_metadata.get(key, default)

    def store_value_in_private_metadata(self, items: dict) -> None:
        """Store key-value pairs in private metadata."""
        if not self.private_metadata:
            self.private_metadata = {}
        self.private_metadata.update(items)

    def clear_private_metadata(self) -> None:
        """Clear all private metadata."""
        self.private_metadata = {}

    def delete_value_from_private_metadata(self, key: str) -> bool:
        """Delete a key from private metadata. Returns True if key existed."""
        if key in self.private_metadata:
            del self.private_metadata[key]
            return True
        return False

    def get_value_from_metadata(self, key: str, default: Any = None) -> Any:
        """Get a value from public metadata by key."""
        return self.metadata.get(key, default)

    def store_value_in_metadata(self, items: dict) -> None:
        """Store key-value pairs in public metadata."""
        if not self.metadata:
            self.metadata = {}
        self.metadata.update(items)

    def clear_metadata(self) -> None:
        """Clear all public metadata."""
        self.metadata = {}

    def delete_value_from_metadata(self, key: str) -> None:
        """Delete a key from public metadata."""
        if key in self.metadata:
            del self.metadata[key]
```

### 17.2 SortableModel

```python
from django.db import models, transaction
from django.db.models import F, Max

class SortableModel(models.Model):
    """Abstract base class for models with manual sort ordering."""
    
    sort_order = models.IntegerField(editable=False, db_index=True, null=True)

    class Meta:
        abstract = True

    def get_ordering_queryset(self):
        """Return the queryset used for ordering. Must be overridden."""
        raise NotImplementedError("Unknown ordering queryset")

    @staticmethod
    def get_max_sort_order(qs):
        """Get the maximum sort_order value in a queryset."""
        existing_max = qs.aggregate(Max("sort_order"))
        return existing_max.get("sort_order__max")

    def save(self, *args, **kwargs):
        """Auto-assign sort_order on creation."""
        if self.pk is None:
            qs = self.get_ordering_queryset()
            existing_max = self.get_max_sort_order(qs)
            self.sort_order = 0 if existing_max is None else existing_max + 1
        super().save(*args, **kwargs)

    @transaction.atomic
    def delete(self, *args, **kwargs):
        """Update sort_order of subsequent items on deletion."""
        if self.sort_order is not None:
            qs = self.get_ordering_queryset()
            qs.filter(sort_order__gt=self.sort_order).update(
                sort_order=F("sort_order") - 1
            )
        super().delete(*args, **kwargs)
```

### 17.3 PublishableModel

```python
import datetime
from django.db import models
from django.db.models import Q
from typing import TypeVar

T = TypeVar("T", bound="PublishableModel")

class PublishedQuerySet(models.QuerySet[T]):
    """QuerySet with published filter."""
    
    def published(self):
        """Filter to only published items."""
        today = datetime.datetime.now(tz=datetime.UTC)
        return self.filter(
            Q(published_at__lte=today) | Q(published_at__isnull=True),
            is_published=True,
        )

PublishableManager = models.Manager.from_queryset(PublishedQuerySet)

class PublishableModel(models.Model):
    """Abstract base class for models with publish status."""
    
    published_at = models.DateTimeField(blank=True, null=True)
    is_published = models.BooleanField(default=False)

    objects = PublishableManager()

    class Meta:
        abstract = True

    @property
    def is_visible(self) -> bool:
        """Check if the item is currently visible (published and not scheduled for future)."""
        return self.is_published and (
            self.published_at is None
            or self.published_at <= datetime.datetime.now(tz=datetime.UTC)
        )
```

### 17.4 ModelWithExternalReference

```python
from django.db import models

class ModelWithExternalReference(models.Model):
    """Abstract base class for models with external system reference."""
    
    external_reference = models.CharField(
        max_length=250,
        unique=True,
        blank=True,
        null=True,
        db_index=True,
    )

    class Meta:
        abstract = True
```

### 17.5 BasePlugin

```python
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Optional, Callable
from collections.abc import Callable
from django.utils.functional import SimpleLazyObject

if TYPE_CHECKING:
    from ..channel.models import Channel
    from .models import PluginConfiguration

PluginConfigurationType = list[dict]

class ConfigurationTypeField:
    """Field types for plugin configuration."""
    STRING = "String"
    MULTILINE = "Multiline"
    BOOLEAN = "Boolean"
    SECRET = "Secret"
    SECRET_MULTILINE = "SecretMultiline"
    PASSWORD = "Password"
    OUTPUT = "OUTPUT"
    
    CHOICES = [
        (STRING, "Field is a String"),
        (MULTILINE, "Field is a Multiline"),
        (BOOLEAN, "Field is a Boolean"),
        (SECRET, "Field is a Secret"),
        (PASSWORD, "Field is a Password"),
        (SECRET_MULTILINE, "Field is a Secret multiline"),
        (OUTPUT, "Field is a read only"),
    ]

class BasePlugin:
    """Abstract base class for Saleor plugins.
    
    All plugin methods receive previous_value parameter containing
    the value calculated by the previous plugin in the queue.
    """
    
    PLUGIN_NAME = ""
    PLUGIN_ID = ""
    PLUGIN_DESCRIPTION = ""
    CONFIG_STRUCTURE = None
    
    CONFIGURATION_PER_CHANNEL = True
    DEFAULT_CONFIGURATION = []
    DEFAULT_ACTIVE = False
    HIDDEN = False

    @classmethod
    def check_plugin_id(cls, plugin_id: str) -> bool:
        """Check if given plugin_id matches with the PLUGIN_ID of this plugin."""
        return cls.PLUGIN_ID == plugin_id

    def __init__(
        self,
        *,
        configuration: PluginConfigurationType,
        active: bool,
        channel: Optional["Channel"] = None,
        requestor_getter: Callable | None = None,
        db_config: Optional["PluginConfiguration"] = None,
        allow_replica: bool = True,
    ):
        self.configuration = self.get_plugin_configuration(configuration)
        self.active = active
        self.channel = channel
        self.requestor = (
            SimpleLazyObject(requestor_getter) if requestor_getter else None
        )
        self.db_config = db_config
        self.allow_replica = allow_replica

    def __str__(self):
        return self.PLUGIN_NAME

    @classmethod
    def get_plugin_configuration(cls, configuration: PluginConfigurationType) -> dict:
        """Transform configuration list to dict."""
        return {item["name"]: item["value"] for item in configuration}

    # Event hooks (to be overridden)
    product_created: Callable[["Product", Any], None]
    product_updated: Callable[["Product", Any], None]
    product_deleted: Callable[["Product", Any], None]
```

---

## 18. Quick Reference

### Technology Versions

| Component | Version |
|-----------|---------|
| Python | 3.12.x |
| Django | 5.2.x |
| Graphene | <3.0 |
| graphql-core | >=2.3.2,<3 |
| Celery | >=4.4.5,<6.0 |
| PostgreSQL | 12+ (with pg_trgm extension) |
| Redis | 5.x |
| pytest | >=8.3.2 |

### Critical Naming Conventions

| Element | Convention | Example |
|---------|------------|---------|
| Python files | snake_case | `product_search.py` |
| Python classes | PascalCase | `ProductSearch` |
| Python functions | snake_case | `search_products` |
| Python constants | UPPER_SNAKE_CASE | `PRODUCTS_BATCH_SIZE` |
| GraphQL types | PascalCase | `Product` |
| GraphQL fields | camelCase | `searchVector` |
| GraphQL mutations | PascalCase | `ProductCreate` |
| GraphQL enums | UPPER_SNAKE_CASE values | `NOT_FOUND` |
| Test files | `test_*.py` | `test_product_search.py` |
| Test functions | `test_*` | `test_search_products` |
| Fixtures | snake_case | `product_list` |
| Database tables | `{app}_{model}` | `product_product` |

### Must-Follow Rules

1. **Use fixtures over mocking** - Test fixtures in `tests/fixtures/` directory
2. **Given/When/Then test structure** - Clear separation in test functions
3. **Flat test declarations** - No test classes, use plain functions
4. **GraphQL errors in response** - Return errors in mutation response, not exceptions
5. **Channel-aware queries** - Most product queries require channel parameter
6. **Search vector updates** - Mark `search_index_dirty=True` when product data changes
7. **Celery tasks for heavy work** - Use `@app.task` for background processing
8. **Database replica awareness** - Use `DATABASE_CONNECTION_REPLICA_NAME` for reads

### File Locations

| Purpose | Path |
|---------|------|
| Product models | `saleor/product/models.py` |
| Product search | `saleor/product/search.py` |
| Product tasks | `saleor/product/tasks.py` |
| Product GraphQL schema | `saleor/graphql/product/schema.py` |
| Product GraphQL types | `saleor/graphql/product/types/` |
| Product mutations | `saleor/graphql/product/mutations/` |
| Product filters | `saleor/graphql/product/filters/` |
| Product fixtures | `saleor/product/tests/fixtures/` |
| User model | `saleor/account/models.py` |
| Order model | `saleor/order/models.py` |
| Core base models | `saleor/core/models.py` |
| Attribute models | `saleor/attribute/models/` |
| Settings | `saleor/settings.py` |
| Celery config | `saleor/celeryconf.py` |

### GraphQL Query Template

```graphql
query SearchProducts($search: String!, $channel: String!, $first: Int!) {
  products(search: $search, channel: $channel, first: $first) {
    edges {
      node {
        id
        name
        slug
        description
        category { id name }
        defaultVariant {
          id
          sku
          pricing {
            price { gross { amount currency } }
          }
        }
        thumbnail { url alt }
      }
    }
    pageInfo {
      hasNextPage
      endCursor
    }
    totalCount
  }
}
```

### Common Test Fixtures

```python
# Available from saleor/product/tests/fixtures/
@pytest.fixture
def product(product_type, category, warehouse, channel_USD)

@pytest.fixture  
def product_list(product_type, category, channel_USD)

@pytest.fixture
def product_type(attribute, attribute_without_values)

@pytest.fixture
def category()

# Available from saleor/account/tests/fixtures/
@pytest.fixture
def customer_user()

@pytest.fixture
def staff_user()

# Available from saleor/channel/tests/fixtures/
@pytest.fixture
def channel_USD()
```

---

**Constitution complete with all 18 sections.**

This document provides the patterns, interfaces, models, and conventions needed to build an AI-Powered Product Search & Recommendations feature that can be migrated back into the Saleor codebase with minimal refactoring.
