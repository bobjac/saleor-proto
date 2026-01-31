"""Recommendation engine for AI Search.

Provides:
- Similar products based on embedding similarity
- Frequently bought together recommendations
- Personalized recommendations based on user history
"""

import logging
from dataclasses import dataclass
from typing import TYPE_CHECKING

from django.conf import settings
from django.db.models import Count, F

from saleor.ai_search import (
    DEFAULT_SIMILAR_PRODUCTS_LIMIT,
    DEFAULT_MIN_SIMILARITY_SCORE,
    DEFAULT_FREQUENTLY_BOUGHT_LIMIT,
)
from saleor.ai_search.models import ProductCoOccurrence, ProductEmbedding, UserSearchPreference
from saleor.ai_search.utils.vector import cosine_similarity

if TYPE_CHECKING:
    from saleor.channel.models import Channel
    from saleor.product.models import Product
    from saleor.account.models import User

logger = logging.getLogger(__name__)


@dataclass
class RecommendationResult:
    """Single recommendation result."""

    product: "Product"
    score: float
    reason: str


@dataclass
class SimilarProductResult:
    """Similar product result with similarity score."""

    product: "Product"
    similarity_score: float


@dataclass
class FrequentlyBoughtTogetherResult:
    """Frequently bought together result."""

    product: "Product"
    co_occurrence_count: int
    confidence: float


class RecommendationEngine:
    """Engine for generating product recommendations.

    Provides multiple recommendation strategies:
    - Similar products (embedding-based)
    - Frequently bought together (order history)
    - Personalized (user preference + style matching)
    """

    def __init__(self):
        """Initialize recommendation engine."""
        self.db_conn = getattr(settings, "DATABASE_CONNECTION_REPLICA_NAME", "default")

    def get_similar_products(
        self,
        product: "Product",
        channel: "Channel",
        limit: int = DEFAULT_SIMILAR_PRODUCTS_LIMIT,
        min_similarity: float = DEFAULT_MIN_SIMILARITY_SCORE,
    ) -> list[SimilarProductResult]:
        """Get products similar to given product based on embeddings.

        Args:
            product: Source product
            channel: Channel for filtering availability
            limit: Maximum number of results
            min_similarity: Minimum similarity score (0-1)

        Returns:
            List of similar products with scores
        """
        # Get source product embedding
        try:
            source_embedding = ProductEmbedding.objects.get(product=product)
        except ProductEmbedding.DoesNotExist:
            logger.warning(f"No embedding for product {product.id}")
            return []

        # Get other products with embeddings in same channel
        from saleor.product.models import Product

        candidates = (
            Product.objects.using(self.db_conn)
            .filter(
                channel_listings__channel=channel,
                channel_listings__is_published=True,
                embedding__isnull=False,
            )
            .exclude(id=product.id)
            .select_related("embedding", "category")
        )

        # Calculate similarities
        results = []
        for candidate in candidates:
            try:
                similarity = cosine_similarity(
                    source_embedding.embedding,
                    candidate.embedding.embedding,
                )

                if similarity >= min_similarity:
                    results.append(
                        SimilarProductResult(
                            product=candidate,
                            similarity_score=similarity,
                        )
                    )
            except Exception as e:
                logger.warning(f"Similarity calculation error: {e}")
                continue

        # Sort by similarity
        results.sort(key=lambda r: r.similarity_score, reverse=True)

        return results[:limit]

    def get_frequently_bought_together(
        self,
        product: "Product",
        channel: "Channel",
        limit: int = DEFAULT_FREQUENTLY_BOUGHT_LIMIT,
    ) -> list[FrequentlyBoughtTogetherResult]:
        """Get products frequently bought together with given product.

        Uses pre-computed co-occurrence data from ProductCoOccurrence model.

        Args:
            product: Source product
            channel: Channel for filtering
            limit: Maximum number of results

        Returns:
            List of frequently bought together products
        """
        from saleor.product.models import Product

        # Query co-occurrences
        co_occurrences = (
            ProductCoOccurrence.objects.using(self.db_conn)
            .filter(
                channel=channel,
            )
            .filter(
                # Product can be in either position
                models.Q(product_a=product) | models.Q(product_b=product)
            )
            .order_by("-confidence_score")[:limit]
        )

        results = []
        for co in co_occurrences:
            # Get the other product in the pair
            other_product = (
                co.product_b if co.product_a_id == product.id else co.product_a
            )

            # Verify product is still available
            if self._is_product_available(other_product, channel):
                results.append(
                    FrequentlyBoughtTogetherResult(
                        product=other_product,
                        co_occurrence_count=co.occurrence_count,
                        confidence=co.confidence_score,
                    )
                )

        return results

    def get_personalized_recommendations(
        self,
        user: "User",
        channel: "Channel",
        recommendation_type: str = "based_on_style",
        limit: int = 10,
    ) -> list[RecommendationResult]:
        """Get personalized recommendations for a user.

        Recommendation types:
        - based_on_style: Products matching user's purchase style
        - new_for_you: New arrivals matching preferences
        - continue_shopping: Products user viewed but didn't buy
        - trending_for_you: Trending in user's categories

        Args:
            user: User to get recommendations for
            channel: Channel for filtering
            recommendation_type: Type of recommendation
            limit: Maximum number of results

        Returns:
            List of personalized recommendations
        """
        # Check if user has personalization enabled
        try:
            preferences = UserSearchPreference.objects.get(user=user)
            if not preferences.personalization_enabled:
                return []
        except UserSearchPreference.DoesNotExist:
            preferences = None

        if recommendation_type == "based_on_style":
            return self._get_style_recommendations(user, preferences, channel, limit)
        elif recommendation_type == "new_for_you":
            return self._get_new_arrivals_recommendations(user, preferences, channel, limit)
        elif recommendation_type == "trending_for_you":
            return self._get_trending_recommendations(user, preferences, channel, limit)
        else:
            logger.warning(f"Unknown recommendation type: {recommendation_type}")
            return []

    def _get_style_recommendations(
        self,
        user: "User",
        preferences: UserSearchPreference | None,
        channel: "Channel",
        limit: int,
    ) -> list[RecommendationResult]:
        """Get recommendations based on user's purchase style.

        Uses style embedding computed from purchase history.
        """
        if not preferences or not preferences.style_embedding:
            # Fall back to category-based recommendations
            return self._get_category_recommendations(user, preferences, channel, limit)

        from saleor.product.models import Product

        # Find products similar to user's style embedding
        candidates = (
            Product.objects.using(self.db_conn)
            .filter(
                channel_listings__channel=channel,
                channel_listings__is_published=True,
                embedding__isnull=False,
            )
            .select_related("embedding", "category")
        )

        results = []
        for candidate in candidates:
            try:
                similarity = cosine_similarity(
                    preferences.style_embedding,
                    candidate.embedding.embedding,
                )

                if similarity >= 0.5:
                    results.append(
                        RecommendationResult(
                            product=candidate,
                            score=similarity,
                            reason="Matches your style",
                        )
                    )
            except Exception as e:
                logger.warning(f"Style matching error: {e}")
                continue

        results.sort(key=lambda r: r.score, reverse=True)
        return results[:limit]

    def _get_category_recommendations(
        self,
        user: "User",
        preferences: UserSearchPreference | None,
        channel: "Channel",
        limit: int,
    ) -> list[RecommendationResult]:
        """Get recommendations based on preferred categories."""
        from saleor.product.models import Product

        # Get user's purchased categories if no preferences
        if preferences and preferences.preferred_categories:
            category_ids = preferences.preferred_categories
        else:
            category_ids = self._get_user_category_history(user)

        if not category_ids:
            # No category data, return popular products
            return self._get_popular_products(channel, limit)

        products = (
            Product.objects.using(self.db_conn)
            .filter(
                channel_listings__channel=channel,
                channel_listings__is_published=True,
                category_id__in=category_ids,
            )
            .order_by("-created_at")[:limit]
        )

        return [
            RecommendationResult(
                product=p,
                score=0.7,
                reason="Based on your interests",
            )
            for p in products
        ]

    def _get_new_arrivals_recommendations(
        self,
        user: "User",
        preferences: UserSearchPreference | None,
        channel: "Channel",
        limit: int,
    ) -> list[RecommendationResult]:
        """Get new arrivals matching user preferences."""
        from saleor.product.models import Product
        from django.utils import timezone
        from datetime import timedelta

        # Get recent products (last 30 days)
        recent_date = timezone.now() - timedelta(days=30)

        qs = Product.objects.using(self.db_conn).filter(
            channel_listings__channel=channel,
            channel_listings__is_published=True,
            created_at__gte=recent_date,
        )

        # Filter by preferred categories if available
        if preferences and preferences.preferred_categories:
            qs = qs.filter(category_id__in=preferences.preferred_categories)

        products = qs.order_by("-created_at")[:limit]

        return [
            RecommendationResult(
                product=p,
                score=0.8,
                reason="New arrival for you",
            )
            for p in products
        ]

    def _get_trending_recommendations(
        self,
        user: "User",
        preferences: UserSearchPreference | None,
        channel: "Channel",
        limit: int,
    ) -> list[RecommendationResult]:
        """Get trending products in user's preferred categories."""
        from saleor.product.models import Product
        from saleor.order.models import OrderLine
        from django.utils import timezone
        from datetime import timedelta

        # Get user's categories
        if preferences and preferences.preferred_categories:
            category_ids = preferences.preferred_categories
        else:
            category_ids = self._get_user_category_history(user)

        # Get trending products (most ordered in last 7 days)
        recent_date = timezone.now() - timedelta(days=7)

        trending_product_ids = (
            OrderLine.objects.filter(
                order__created_at__gte=recent_date,
                variant__product__category_id__in=category_ids if category_ids else [],
            )
            .values("variant__product_id")
            .annotate(order_count=Count("id"))
            .order_by("-order_count")[:limit]
            .values_list("variant__product_id", flat=True)
        )

        products = Product.objects.using(self.db_conn).filter(
            id__in=trending_product_ids,
            channel_listings__channel=channel,
            channel_listings__is_published=True,
        )

        return [
            RecommendationResult(
                product=p,
                score=0.85,
                reason="Trending in your categories",
            )
            for p in products
        ]

    def _get_popular_products(
        self,
        channel: "Channel",
        limit: int,
    ) -> list[RecommendationResult]:
        """Get generally popular products."""
        from saleor.product.models import Product

        products = (
            Product.objects.using(self.db_conn)
            .filter(
                channel_listings__channel=channel,
                channel_listings__is_published=True,
            )
            .order_by("-rating", "-created_at")[:limit]
        )

        return [
            RecommendationResult(
                product=p,
                score=p.rating or 0.5,
                reason="Popular choice",
            )
            for p in products
        ]

    def _get_user_category_history(self, user: "User") -> list[int]:
        """Get category IDs from user's order history."""
        from saleor.order.models import Order

        category_ids = (
            Order.objects.filter(user=user)
            .values("lines__variant__product__category_id")
            .distinct()
            .values_list("lines__variant__product__category_id", flat=True)
        )

        return [cid for cid in category_ids if cid is not None]

    def _is_product_available(self, product: "Product", channel: "Channel") -> bool:
        """Check if product is available in channel."""
        return product.channel_listings.filter(
            channel=channel,
            is_published=True,
        ).exists()


# Need to import models for Q object
from django.db import models


def compute_co_occurrences(
    channel: "Channel",
    min_orders: int = 2,
    days_back: int = 90,
):
    """Compute product co-occurrence scores from order history.

    This should be run periodically to update co-occurrence data.

    Args:
        channel: Channel to compute for
        min_orders: Minimum co-occurrence count to store
        days_back: Number of days of order history to analyze
    """
    from saleor.order.models import Order, OrderLine
    from django.utils import timezone
    from datetime import timedelta
    from collections import defaultdict

    logger.info(f"Computing co-occurrences for channel {channel.slug}")

    # Get orders from the time period
    start_date = timezone.now() - timedelta(days=days_back)

    orders = Order.objects.filter(
        channel=channel,
        created_at__gte=start_date,
    ).prefetch_related("lines__variant__product")

    # Count co-occurrences
    co_occurrence_counts = defaultdict(int)

    for order in orders:
        # Get unique products in this order
        product_ids = set()
        for line in order.lines.all():
            if line.variant and line.variant.product_id:
                product_ids.add(line.variant.product_id)

        # Count pairs
        product_ids = sorted(product_ids)
        for i, pid_a in enumerate(product_ids):
            for pid_b in product_ids[i + 1:]:
                co_occurrence_counts[(pid_a, pid_b)] += 1

    # Calculate confidence scores and store
    total_orders = orders.count() or 1

    stored_count = 0
    for (pid_a, pid_b), count in co_occurrence_counts.items():
        if count >= min_orders:
            confidence = count / total_orders

            ProductCoOccurrence.objects.update_or_create(
                product_a_id=pid_a,
                product_b_id=pid_b,
                channel=channel,
                defaults={
                    "occurrence_count": count,
                    "confidence_score": confidence,
                },
            )
            stored_count += 1

    logger.info(f"Stored {stored_count} co-occurrence records for channel {channel.slug}")
