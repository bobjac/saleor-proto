"""Custom model managers for AI Search."""

from django.db import models
from django.db.models import QuerySet


class ProductEmbeddingQuerySet(QuerySet):
    """Custom QuerySet for ProductEmbedding model."""

    def for_products(self, product_ids: list[int]) -> "ProductEmbeddingQuerySet":
        """Filter embeddings for specific product IDs."""
        return self.filter(product_id__in=product_ids)

    def with_model(self, model_name: str) -> "ProductEmbeddingQuerySet":
        """Filter embeddings by model name."""
        return self.filter(embedding_model=model_name)

    def outdated(self, version: str) -> "ProductEmbeddingQuerySet":
        """Get embeddings that need updating (different version)."""
        return self.exclude(embedding_version=version)


class ProductEmbeddingManager(models.Manager):
    """Custom manager for ProductEmbedding model."""

    def get_queryset(self) -> ProductEmbeddingQuerySet:
        """Return custom queryset."""
        return ProductEmbeddingQuerySet(self.model, using=self._db)

    def for_products(self, product_ids: list[int]) -> ProductEmbeddingQuerySet:
        """Filter embeddings for specific product IDs."""
        return self.get_queryset().for_products(product_ids)

    def get_embedding_for_product(self, product_id: int) -> list[float] | None:
        """Get embedding vector for a single product.

        Args:
            product_id: Product ID

        Returns:
            Embedding vector or None if not found
        """
        try:
            embedding = self.get(product_id=product_id)
            return embedding.embedding
        except self.model.DoesNotExist:
            return None


class SearchQueryQuerySet(QuerySet):
    """Custom QuerySet for SearchQuery model."""

    def for_channel(self, channel_slug: str) -> "SearchQueryQuerySet":
        """Filter queries for a specific channel."""
        return self.filter(channel__slug=channel_slug)

    def for_user(self, user_id: int) -> "SearchQueryQuerySet":
        """Filter queries for a specific user."""
        return self.filter(user_id=user_id)

    def ai_searches(self) -> "SearchQueryQuerySet":
        """Filter to only AI-powered searches."""
        return self.filter(used_ai_search=True)

    def with_clicks(self) -> "SearchQueryQuerySet":
        """Filter to queries that had at least one click."""
        return self.exclude(clicked_product_ids=[])

    def with_purchases(self) -> "SearchQueryQuerySet":
        """Filter to queries that resulted in purchases."""
        return self.exclude(purchased_product_ids=[])


class SearchQueryManager(models.Manager):
    """Custom manager for SearchQuery model."""

    def get_queryset(self) -> SearchQueryQuerySet:
        """Return custom queryset."""
        return SearchQueryQuerySet(self.model, using=self._db)

    def for_channel(self, channel_slug: str) -> SearchQueryQuerySet:
        """Filter queries for a specific channel."""
        return self.get_queryset().for_channel(channel_slug)


class ProductCoOccurrenceQuerySet(QuerySet):
    """Custom QuerySet for ProductCoOccurrence model."""

    def for_product(self, product_id: int) -> "ProductCoOccurrenceQuerySet":
        """Get co-occurrences involving a specific product."""
        return self.filter(
            models.Q(product_a_id=product_id) | models.Q(product_b_id=product_id)
        )

    def for_channel(self, channel_id: int) -> "ProductCoOccurrenceQuerySet":
        """Filter by channel."""
        return self.filter(channel_id=channel_id)

    def top_recommendations(self, limit: int = 5) -> "ProductCoOccurrenceQuerySet":
        """Get top recommendations by confidence score."""
        return self.order_by("-confidence_score")[:limit]


class ProductCoOccurrenceManager(models.Manager):
    """Custom manager for ProductCoOccurrence model."""

    def get_queryset(self) -> ProductCoOccurrenceQuerySet:
        """Return custom queryset."""
        return ProductCoOccurrenceQuerySet(self.model, using=self._db)

    def for_product(self, product_id: int) -> ProductCoOccurrenceQuerySet:
        """Get co-occurrences involving a specific product."""
        return self.get_queryset().for_product(product_id)

    def get_frequently_bought_together(
        self,
        product_id: int,
        channel_id: int,
        limit: int = 5,
    ) -> list:
        """Get products frequently bought together with given product.

        Args:
            product_id: Source product ID
            channel_id: Channel ID for filtering
            limit: Maximum number of recommendations

        Returns:
            List of product IDs with confidence scores
        """
        co_occurrences = (
            self.for_product(product_id)
            .for_channel(channel_id)
            .top_recommendations(limit)
        )

        results = []
        for co in co_occurrences:
            # Return the other product in the pair
            other_id = (
                co.product_b_id if co.product_a_id == product_id else co.product_a_id
            )
            results.append({
                "product_id": other_id,
                "confidence": co.confidence_score,
                "count": co.occurrence_count,
            })

        return results
