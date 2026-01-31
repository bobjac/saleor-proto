"""Django models for AI-Powered Search & Recommendations.

These models store:
- Product embeddings for semantic search
- User search preferences for personalization
- Search query logs for analytics
- Product co-occurrence data for "Frequently Bought Together"
"""

from uuid import uuid4

from django.contrib.postgres.indexes import GinIndex
from django.db import models
from django.db.models import JSONField

from saleor.ai_search import DEFAULT_EMBEDDING_DIMENSIONS


class ProductEmbedding(models.Model):
    """Stores vector embedding for a product.

    Uses pgvector for efficient similarity search. Each product has at most
    one embedding, which is regenerated when product data changes.
    """

    product = models.OneToOneField(
        "product.Product",
        on_delete=models.CASCADE,
        related_name="embedding",
        primary_key=True,
    )

    # Vector embedding stored as array (pgvector will handle this)
    # In production with pgvector, this would be: VectorField(dimensions=1536)
    # For compatibility, we store as JSONField and convert
    embedding = JSONField(
        help_text="Vector embedding as list of floats",
    )

    # Embedding metadata
    embedding_model = models.CharField(
        max_length=100,
        help_text="Model used to generate embedding (e.g., text-embedding-ada-002)",
    )
    embedding_version = models.CharField(
        max_length=50,
        help_text="Version identifier for tracking model updates",
    )
    dimensions = models.IntegerField(
        default=DEFAULT_EMBEDDING_DIMENSIONS,
        help_text="Number of dimensions in the embedding vector",
    )

    # Source text hash for change detection
    source_text_hash = models.CharField(
        max_length=64,
        help_text="SHA256 hash of the source text used for embedding",
    )

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = "ai_search"
        verbose_name = "Product Embedding"
        verbose_name_plural = "Product Embeddings"
        indexes = [
            models.Index(fields=["embedding_model"]),
            models.Index(fields=["updated_at"]),
        ]

    def __str__(self):
        return f"Embedding for {self.product.name}"


class UserSearchPreference(models.Model):
    """Stores user preferences for personalized search.

    Includes category preferences, brand affinities, size information,
    and computed style embeddings based on purchase history.
    """

    user = models.OneToOneField(
        "account.User",
        on_delete=models.CASCADE,
        related_name="search_preference",
        primary_key=True,
    )

    # Preference data stored as JSON for flexibility
    preferred_categories = JSONField(
        default=list,
        help_text="List of preferred category IDs",
    )
    preferred_brands = JSONField(
        default=list,
        help_text="List of preferred brand values from attributes",
    )
    size_preferences = JSONField(
        default=dict,
        help_text="Size preferences by category (e.g., {'clothing': 'M', 'shoes': '10'})",
    )
    price_range = JSONField(
        default=dict,
        help_text="Price range preferences (e.g., {'min': 0, 'max': 500})",
    )

    # Computed style embedding from purchase history
    # In production with pgvector: VectorField(dimensions=1536, null=True)
    style_embedding = JSONField(
        null=True,
        blank=True,
        help_text="Computed style embedding based on purchase history",
    )

    # Privacy controls
    personalization_enabled = models.BooleanField(
        default=True,
        help_text="Whether the user has opted into personalization",
    )

    # Metadata (following constitution ModelWithMetadata pattern)
    metadata = JSONField(
        blank=True,
        default=dict,
        help_text="Public metadata",
    )
    private_metadata = JSONField(
        blank=True,
        default=dict,
        help_text="Private metadata",
    )

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = "ai_search"
        verbose_name = "User Search Preference"
        verbose_name_plural = "User Search Preferences"
        indexes = [
            GinIndex(fields=["metadata"], name="userpref_meta_idx"),
            GinIndex(fields=["private_metadata"], name="userpref_p_meta_idx"),
        ]

    def __str__(self):
        return f"Search preferences for {self.user.email}"

    def get_value_from_metadata(self, key: str, default=None):
        """Get a value from public metadata."""
        return self.metadata.get(key, default)

    def store_value_in_metadata(self, items: dict):
        """Store key-value pairs in public metadata."""
        if not self.metadata:
            self.metadata = {}
        self.metadata.update(items)

    def get_value_from_private_metadata(self, key: str, default=None):
        """Get a value from private metadata."""
        return self.private_metadata.get(key, default)

    def store_value_in_private_metadata(self, items: dict):
        """Store key-value pairs in private metadata."""
        if not self.private_metadata:
            self.private_metadata = {}
        self.private_metadata.update(items)


class SearchQuery(models.Model):
    """Logs search queries for analytics and improvement.

    Records both the query text and its embedding, along with
    engagement metrics like clicks and purchases.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid4,
        editable=False,
    )

    # Query data
    query_text = models.TextField(
        help_text="The natural language query text",
    )
    query_embedding = JSONField(
        null=True,
        blank=True,
        help_text="Vector embedding of the query",
    )

    # Context
    user = models.ForeignKey(
        "account.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="search_queries",
        help_text="User who made the search (null for anonymous)",
    )
    channel = models.ForeignKey(
        "channel.Channel",
        on_delete=models.CASCADE,
        related_name="search_queries",
    )
    session_id = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        help_text="Session identifier for anonymous users",
    )

    # Results metadata
    result_count = models.IntegerField(
        help_text="Number of results returned",
    )
    used_ai_search = models.BooleanField(
        help_text="Whether AI search was used (vs traditional fallback)",
    )
    fallback_used = models.BooleanField(
        default=False,
        help_text="Whether fallback search was triggered",
    )
    ai_confidence = models.FloatField(
        null=True,
        blank=True,
        help_text="AI confidence score for the search",
    )

    # Parsed intent (stored for analysis)
    parsed_intent = JSONField(
        null=True,
        blank=True,
        help_text="AI-parsed intent from the query",
    )

    # Engagement tracking
    clicked_product_ids = JSONField(
        default=list,
        help_text="Product IDs that were clicked from results",
    )
    purchased_product_ids = JSONField(
        default=list,
        help_text="Product IDs that were purchased from results",
    )

    # Performance
    response_time_ms = models.IntegerField(
        null=True,
        blank=True,
        help_text="Search response time in milliseconds",
    )

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = "ai_search"
        verbose_name = "Search Query"
        verbose_name_plural = "Search Queries"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["channel", "created_at"]),
            models.Index(fields=["user", "created_at"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["used_ai_search"]),
        ]

    def __str__(self):
        return f"Search: '{self.query_text[:50]}...' ({self.result_count} results)"

    def record_click(self, product_id: int):
        """Record a product click from search results."""
        if product_id not in self.clicked_product_ids:
            self.clicked_product_ids.append(product_id)
            self.save(update_fields=["clicked_product_ids"])

    def record_purchase(self, product_id: int):
        """Record a product purchase from search results."""
        if product_id not in self.purchased_product_ids:
            self.purchased_product_ids.append(product_id)
            self.save(update_fields=["purchased_product_ids"])


class ProductCoOccurrence(models.Model):
    """Caches co-purchase relationships between products.

    Used for "Frequently Bought Together" recommendations.
    Computed periodically from order history.
    """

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
        related_name="product_co_occurrences",
    )

    # Metrics
    occurrence_count = models.IntegerField(
        default=0,
        help_text="Number of times products were bought together",
    )
    confidence_score = models.FloatField(
        help_text="Computed confidence score (0.0-1.0)",
    )

    # Timestamps
    computed_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = "ai_search"
        verbose_name = "Product Co-occurrence"
        verbose_name_plural = "Product Co-occurrences"
        unique_together = [["product_a", "product_b", "channel"]]
        indexes = [
            models.Index(
                fields=["product_a", "channel", "-confidence_score"],
                name="cooccur_product_a_idx",
            ),
            models.Index(
                fields=["product_b", "channel", "-confidence_score"],
                name="cooccur_product_b_idx",
            ),
        ]

    def __str__(self):
        return (
            f"Co-occurrence: {self.product_a.name} <-> {self.product_b.name} "
            f"({self.occurrence_count}x, {self.confidence_score:.2f})"
        )

    @classmethod
    def get_or_create_pair(cls, product_a, product_b, channel):
        """Get or create co-occurrence record, ensuring consistent ordering.

        Always stores with lower product ID as product_a to avoid duplicates.
        """
        if product_a.id > product_b.id:
            product_a, product_b = product_b, product_a

        co_occurrence, created = cls.objects.get_or_create(
            product_a=product_a,
            product_b=product_b,
            channel=channel,
            defaults={"occurrence_count": 0, "confidence_score": 0.0},
        )
        return co_occurrence, created


class EmbeddingJob(models.Model):
    """Tracks embedding generation jobs.

    Following constitution JobStatus enum (Section 15.8).
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        SUCCESS = "success", "Success"
        FAILED = "failed", "Failed"
        DELETED = "deleted", "Deleted"

    id = models.UUIDField(
        primary_key=True,
        default=uuid4,
        editable=False,
    )

    # Job scope
    product_ids = JSONField(
        default=list,
        help_text="List of product IDs to generate embeddings for",
    )
    total_products = models.IntegerField(
        default=0,
        help_text="Total number of products in job",
    )
    processed_products = models.IntegerField(
        default=0,
        help_text="Number of products processed so far",
    )

    # Status
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    error_message = models.TextField(
        blank=True,
        null=True,
        help_text="Error message if job failed",
    )

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        app_label = "ai_search"
        verbose_name = "Embedding Job"
        verbose_name_plural = "Embedding Jobs"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Embedding Job {self.id} ({self.status})"

    @property
    def progress_percent(self) -> float:
        """Calculate job progress as percentage."""
        if self.total_products == 0:
            return 0.0
        return (self.processed_products / self.total_products) * 100
