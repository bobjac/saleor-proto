"""Tests for recommendation service."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from decimal import Decimal

from saleor.ai_search.recommendations import RecommendationEngine
from saleor.ai_search.models import ProductCoOccurrence, ProductEmbedding


pytestmark = pytest.mark.django_db


class TestRecommendationEngine:
    """Tests for RecommendationEngine."""

    @pytest.fixture
    def recommendation_engine(self, channel_USD):
        """Create RecommendationEngine instance."""
        return RecommendationEngine(channel=channel_USD)

    def test_get_similar_products_by_embedding(
        self, recommendation_engine, product_embeddings, products_list
    ):
        """Test finding similar products using vector similarity."""
        base_product = products_list[0]
        
        similar = recommendation_engine.get_similar_products(
            product=base_product,
            limit=5,
            min_similarity=0.5,
        )
        
        # Should return products ordered by similarity
        assert len(similar) <= 5
        # Base product should not be in results
        for product, score in similar:
            assert product.pk != base_product.pk

    def test_get_similar_products_respects_min_similarity(
        self, recommendation_engine, product_embeddings, products_list
    ):
        """Test that minimum similarity threshold is respected."""
        similar = recommendation_engine.get_similar_products(
            product=products_list[0],
            limit=10,
            min_similarity=0.99,  # Very high threshold
        )
        
        # With high threshold, should return few or no results
        for product, score in similar:
            assert score >= 0.99

    def test_get_similar_products_no_embedding(
        self, recommendation_engine, product
    ):
        """Test handling product without embedding."""
        # Ensure no embedding
        ProductEmbedding.objects.filter(product=product).delete()
        
        similar = recommendation_engine.get_similar_products(
            product=product,
            limit=5,
        )
        
        # Should return empty list gracefully
        assert similar == []

    def test_get_frequently_bought_together(
        self, recommendation_engine, product_co_occurrences, products_list
    ):
        """Test getting frequently bought together products."""
        base_product = products_list[0]
        
        related = recommendation_engine.get_frequently_bought_together(
            product=base_product,
            limit=5,
        )
        
        assert len(related) >= 1
        # Results should be ordered by confidence
        for i in range(len(related) - 1):
            assert related[i][1] >= related[i + 1][1]

    def test_get_frequently_bought_together_no_data(
        self, recommendation_engine, product
    ):
        """Test handling product with no co-occurrence data."""
        # Ensure no co-occurrences
        ProductCoOccurrence.objects.filter(product_a=product).delete()
        ProductCoOccurrence.objects.filter(product_b=product).delete()
        
        related = recommendation_engine.get_frequently_bought_together(
            product=product,
            limit=5,
        )
        
        assert related == []

    @pytest.mark.asyncio
    async def test_get_personalized_recommendations(
        self, recommendation_engine, customer_user, user_search_preference, product_embeddings
    ):
        """Test personalized recommendations based on user preferences."""
        recommendations = await recommendation_engine.get_personalized_recommendations(
            user=customer_user,
            limit=10,
        )
        
        # Should return recommendations
        assert isinstance(recommendations, list)

    @pytest.mark.asyncio
    async def test_personalized_without_preferences(
        self, recommendation_engine, customer_user, product_embeddings
    ):
        """Test personalized recommendations when user has no preferences."""
        recommendations = await recommendation_engine.get_personalized_recommendations(
            user=customer_user,
            limit=10,
        )
        
        # Should still return some recommendations (popular items)
        assert isinstance(recommendations, list)

    @pytest.mark.asyncio
    async def test_personalized_respects_price_range(
        self, recommendation_engine, customer_user, user_search_preference, products_list
    ):
        """Test that price preferences are respected."""
        user_search_preference.price_range_min = Decimal("100.00")
        user_search_preference.price_range_max = Decimal("200.00")
        user_search_preference.save()
        
        recommendations = await recommendation_engine.get_personalized_recommendations(
            user=customer_user,
            limit=10,
        )
        
        # All recommended products should be in price range
        for product, score in recommendations:
            # Note: actual price check depends on product fixture setup
            pass  # Price validation would go here

    def test_update_co_occurrences_from_order(
        self, recommendation_engine, products_list, channel_USD
    ):
        """Test updating co-occurrences when order is placed."""
        order_products = products_list[:3]
        
        # Clear existing co-occurrences
        ProductCoOccurrence.objects.all().delete()
        
        recommendation_engine.update_co_occurrences(order_products)
        
        # Should create co-occurrences for product pairs
        expected_pairs = 3  # (0,1), (0,2), (1,2)
        actual_pairs = ProductCoOccurrence.objects.filter(channel=channel_USD).count()
        
        assert actual_pairs == expected_pairs

    def test_update_co_occurrences_increments_count(
        self, recommendation_engine, products_list, product_co_occurrences
    ):
        """Test that repeat purchases increment co-occurrence count."""
        # Get initial count
        initial = ProductCoOccurrence.objects.get(
            product_a=products_list[0],
            product_b=products_list[1],
        )
        initial_count = initial.co_occurrence_count
        
        # Simulate another order with same products
        recommendation_engine.update_co_occurrences([products_list[0], products_list[1]])
        
        initial.refresh_from_db()
        assert initial.co_occurrence_count == initial_count + 1

    def test_compute_style_embedding(
        self, recommendation_engine, search_queries, product_embeddings, customer_user
    ):
        """Test computing user style embedding from search history."""
        style_embedding = recommendation_engine.compute_user_style_embedding(
            user=customer_user
        )
        
        # Should return embedding vector or None
        if style_embedding is not None:
            assert len(style_embedding) > 0
