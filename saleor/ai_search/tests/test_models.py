"""Tests for AI Search models."""

import pytest
from decimal import Decimal
from django.db import IntegrityError
from django.utils import timezone

from saleor.ai_search import DEFAULT_EMBEDDING_DIMENSIONS
from saleor.ai_search.models import (
    EmbeddingJob,
    ProductCoOccurrence,
    ProductEmbedding,
    SearchQuery,
    UserSearchPreference,
)


pytestmark = pytest.mark.django_db


class TestProductEmbedding:
    """Tests for ProductEmbedding model."""

    def test_create_product_embedding(self, product, channel_USD):
        """Test creating a product embedding."""
        embedding_vector = [0.1] * DEFAULT_EMBEDDING_DIMENSIONS
        embedding = ProductEmbedding.objects.create(
            product=product,
            channel=channel_USD,
            embedding=embedding_vector,
            text_hash="test_hash",
            embedding_model="text-embedding-3-large",
            embedding_dimensions=DEFAULT_EMBEDDING_DIMENSIONS,
        )
        
        assert embedding.pk is not None
        assert embedding.product == product
        assert embedding.channel == channel_USD
        assert len(embedding.embedding) == DEFAULT_EMBEDDING_DIMENSIONS
        assert embedding.text_hash == "test_hash"

    def test_unique_product_channel_constraint(self, product_embedding, product, channel_USD):
        """Test that product-channel combination is unique."""
        with pytest.raises(IntegrityError):
            ProductEmbedding.objects.create(
                product=product,
                channel=channel_USD,
                embedding=[0.2] * DEFAULT_EMBEDDING_DIMENSIONS,
                text_hash="different_hash",
            )

    def test_embedding_update_timestamp(self, product_embedding):
        """Test that updated_at is modified on save."""
        original_updated = product_embedding.updated_at
        product_embedding.text_hash = "new_hash"
        product_embedding.save()
        
        product_embedding.refresh_from_db()
        assert product_embedding.updated_at > original_updated

    def test_get_by_channel_manager(self, product_embeddings, channel_USD):
        """Test custom manager method for channel filtering."""
        embeddings = ProductEmbedding.objects.get_by_channel(channel_USD)
        assert embeddings.count() == len(product_embeddings)


class TestUserSearchPreference:
    """Tests for UserSearchPreference model."""

    def test_create_user_preference(self, customer_user):
        """Test creating user search preference."""
        preference = UserSearchPreference.objects.create(
            user=customer_user,
            enable_personalization=True,
            preferred_categories=["clothing"],
        )
        
        assert preference.pk is not None
        assert preference.user == customer_user
        assert preference.enable_personalization is True
        assert "clothing" in preference.preferred_categories

    def test_default_values(self, customer_user):
        """Test default values for optional fields."""
        preference = UserSearchPreference.objects.create(user=customer_user)
        
        assert preference.enable_personalization is True
        assert preference.enable_history is True
        assert preference.preferred_categories == []
        assert preference.preferred_brands == []
        assert preference.price_range_min is None
        assert preference.price_range_max is None

    def test_price_range_validation(self, customer_user):
        """Test price range as valid decimals."""
        preference = UserSearchPreference.objects.create(
            user=customer_user,
            price_range_min=Decimal("10.00"),
            price_range_max=Decimal("100.00"),
        )
        
        assert preference.price_range_min == Decimal("10.00")
        assert preference.price_range_max == Decimal("100.00")


class TestSearchQuery:
    """Tests for SearchQuery model."""

    def test_create_search_query(self, customer_user, channel_USD):
        """Test creating a search query record."""
        query = SearchQuery.objects.create(
            user=customer_user,
            channel=channel_USD,
            query="red dress",
            parsed_intent={"keywords": ["red", "dress"]},
            results_count=25,
            ai_confidence=0.92,
        )
        
        assert query.pk is not None
        assert query.query == "red dress"
        assert query.parsed_intent["keywords"] == ["red", "dress"]
        assert query.ai_confidence == 0.92

    def test_anonymous_search_query(self, channel_USD):
        """Test creating search query without user."""
        query = SearchQuery.objects.create(
            channel=channel_USD,
            query="anonymous search",
        )
        
        assert query.user is None
        assert query.query == "anonymous search"

    def test_fallback_flag(self, channel_USD):
        """Test fallback flag when AI confidence is low."""
        query = SearchQuery.objects.create(
            channel=channel_USD,
            query="rare item",
            ai_confidence=0.3,
            used_fallback=True,
        )
        
        assert query.used_fallback is True


class TestProductCoOccurrence:
    """Tests for ProductCoOccurrence model."""

    def test_create_co_occurrence(self, products_list, channel_USD):
        """Test creating product co-occurrence."""
        co_occurrence = ProductCoOccurrence.objects.create(
            product_a=products_list[0],
            product_b=products_list[1],
            channel=channel_USD,
            co_occurrence_count=5,
            confidence_score=0.85,
        )
        
        assert co_occurrence.pk is not None
        assert co_occurrence.co_occurrence_count == 5
        assert co_occurrence.confidence_score == 0.85

    def test_unique_product_pair_constraint(self, product_co_occurrences, products_list, channel_USD):
        """Test unique constraint on product pair."""
        with pytest.raises(IntegrityError):
            ProductCoOccurrence.objects.create(
                product_a=products_list[0],
                product_b=products_list[1],
                channel=channel_USD,
            )

    def test_get_frequently_bought_together(self, product_co_occurrences, products_list, channel_USD):
        """Test manager method for frequently bought together."""
        related = ProductCoOccurrence.objects.get_frequently_bought_together(
            products_list[0], channel_USD
        )
        # First product should have co-occurrences with products 1, 2, 3
        assert related.count() >= 1


class TestEmbeddingJob:
    """Tests for EmbeddingJob model."""

    def test_create_embedding_job(self, channel_USD, staff_user):
        """Test creating an embedding job."""
        job = EmbeddingJob.objects.create(
            channel=channel_USD,
            total_products=100,
            created_by=staff_user,
        )
        
        assert job.pk is not None
        assert job.status == "pending"
        assert job.total_products == 100
        assert job.processed_products == 0

    def test_job_status_transitions(self, embedding_job):
        """Test job status changes."""
        # Start processing
        embedding_job.status = "processing"
        embedding_job.started_at = timezone.now()
        embedding_job.save()
        
        assert embedding_job.status == "processing"
        assert embedding_job.started_at is not None
        
        # Complete
        embedding_job.status = "completed"
        embedding_job.completed_at = timezone.now()
        embedding_job.processed_products = embedding_job.total_products
        embedding_job.save()
        
        assert embedding_job.status == "completed"
        assert embedding_job.completed_at is not None

    def test_job_with_failures(self, embedding_job):
        """Test job with some failures."""
        embedding_job.status = "completed"
        embedding_job.processed_products = 7
        embedding_job.failed_products = 3
        embedding_job.save()
        
        assert embedding_job.processed_products + embedding_job.failed_products == 10
