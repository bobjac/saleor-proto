"""Test fixtures for AI Search module."""

import pytest
from decimal import Decimal
from django.utils import timezone
from model_bakery import baker

from saleor.ai_search import DEFAULT_EMBEDDING_DIMENSIONS
from saleor.ai_search.models import (
    EmbeddingJob,
    ProductCoOccurrence,
    ProductEmbedding,
    SearchQuery,
    UserSearchPreference,
)


@pytest.fixture
def product_embedding(product, channel_USD):
    """Create a ProductEmbedding for testing."""
    embedding_vector = [0.1] * DEFAULT_EMBEDDING_DIMENSIONS
    return ProductEmbedding.objects.create(
        product=product,
        channel=channel_USD,
        embedding=embedding_vector,
        text_hash="test_hash_123",
        embedding_model="text-embedding-3-large",
        embedding_dimensions=DEFAULT_EMBEDDING_DIMENSIONS,
    )


@pytest.fixture
def product_embeddings(products_list, channel_USD):
    """Create ProductEmbeddings for multiple products."""
    embeddings = []
    for i, product in enumerate(products_list[:5]):
        # Create varied embeddings for similarity testing
        embedding_vector = [0.1 + (i * 0.05)] * DEFAULT_EMBEDDING_DIMENSIONS
        embedding = ProductEmbedding.objects.create(
            product=product,
            channel=channel_USD,
            embedding=embedding_vector,
            text_hash=f"test_hash_{i}",
            embedding_model="text-embedding-3-large",
            embedding_dimensions=DEFAULT_EMBEDDING_DIMENSIONS,
        )
        embeddings.append(embedding)
    return embeddings


@pytest.fixture
def user_search_preference(customer_user):
    """Create UserSearchPreference for testing."""
    return UserSearchPreference.objects.create(
        user=customer_user,
        enable_personalization=True,
        enable_history=True,
        preferred_categories=["clothing", "electronics"],
        preferred_brands=["brand-a", "brand-b"],
        price_range_min=Decimal("10.00"),
        price_range_max=Decimal("500.00"),
    )


@pytest.fixture
def search_queries(customer_user, channel_USD):
    """Create SearchQuery records for testing."""
    queries = []
    search_terms = [
        ("red dress", True),
        ("blue jeans", True),
        ("winter jacket", False),
        ("running shoes", True),
    ]
    for query_text, success in search_terms:
        search_query = SearchQuery.objects.create(
            user=customer_user,
            channel=channel_USD,
            query=query_text,
            parsed_intent={
                "keywords": query_text.split(),
                "intent": "product_search",
            },
            results_count=10 if success else 0,
            ai_confidence=0.85 if success else 0.3,
            used_fallback=not success,
        )
        queries.append(search_query)
    return queries


@pytest.fixture
def product_co_occurrences(products_list, channel_USD):
    """Create ProductCoOccurrence records for testing."""
    co_occurrences = []
    # Create co-occurrences between first few products
    for i in range(3):
        for j in range(i + 1, 4):
            co_occurrence = ProductCoOccurrence.objects.create(
                product_a=products_list[i],
                product_b=products_list[j],
                channel=channel_USD,
                co_occurrence_count=10 - abs(i - j),
                confidence_score=0.9 - (abs(i - j) * 0.1),
            )
            co_occurrences.append(co_occurrence)
    return co_occurrences


@pytest.fixture
def embedding_job(products_list, channel_USD, staff_user):
    """Create an EmbeddingJob for testing."""
    return EmbeddingJob.objects.create(
        channel=channel_USD,
        status="pending",
        total_products=len(products_list),
        processed_products=0,
        failed_products=0,
        created_by=staff_user,
    )


@pytest.fixture
def completed_embedding_job(products_list, channel_USD, staff_user):
    """Create a completed EmbeddingJob for testing."""
    return EmbeddingJob.objects.create(
        channel=channel_USD,
        status="completed",
        total_products=10,
        processed_products=10,
        failed_products=0,
        created_by=staff_user,
        started_at=timezone.now(),
        completed_at=timezone.now(),
    )


@pytest.fixture
def failed_embedding_job(channel_USD, staff_user):
    """Create a failed EmbeddingJob for testing."""
    return EmbeddingJob.objects.create(
        channel=channel_USD,
        status="failed",
        total_products=10,
        processed_products=3,
        failed_products=7,
        error_message="Azure OpenAI API rate limit exceeded",
        created_by=staff_user,
        started_at=timezone.now(),
        completed_at=timezone.now(),
    )
