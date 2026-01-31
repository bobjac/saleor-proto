"""DataLoader for product embeddings."""

from collections.abc import Iterable

from promise import Promise
from promise.dataloader import DataLoader

from saleor.ai_search.models import ProductEmbedding


class ProductEmbeddingLoader(DataLoader):
    """DataLoader for batched product embedding retrieval.

    Following constitution DataLoader pattern (Section 14.2).
    """

    context_key = "product_embedding_loader"

    def __init__(self, context):
        """Initialize loader with context.

        Args:
            context: GraphQL context
        """
        self.context = context
        self.database_connection_name = self._get_connection_name()
        super().__init__()

    def _get_connection_name(self) -> str:
        """Get database connection name based on context."""
        # Use replica for read-only operations if available
        if hasattr(self.context, "allow_replica") and self.context.allow_replica:
            from django.conf import settings
            return getattr(settings, "DATABASE_CONNECTION_REPLICA_NAME", "default")
        return "default"

    def batch_load_fn(self, product_ids: Iterable[int]) -> Promise:
        """Load embeddings for multiple products.

        Args:
            product_ids: Iterable of product IDs

        Returns:
            Promise resolving to list of embeddings in same order as IDs
        """
        product_ids = list(product_ids)

        # Fetch embeddings
        embeddings = ProductEmbedding.objects.using(
            self.database_connection_name
        ).filter(product_id__in=product_ids)

        # Build lookup map
        embedding_map = {e.product_id: e for e in embeddings}

        # Return in same order as input
        return Promise.resolve([
            embedding_map.get(pid) for pid in product_ids
        ])


class ProductEmbeddingExistsLoader(DataLoader):
    """DataLoader for checking if products have embeddings."""

    context_key = "product_embedding_exists_loader"

    def __init__(self, context):
        self.context = context
        super().__init__()

    def batch_load_fn(self, product_ids: Iterable[int]) -> Promise:
        """Check which products have embeddings.

        Args:
            product_ids: Iterable of product IDs

        Returns:
            Promise resolving to list of booleans
        """
        product_ids = list(product_ids)

        # Get IDs of products with embeddings
        existing_ids = set(
            ProductEmbedding.objects.filter(
                product_id__in=product_ids
            ).values_list("product_id", flat=True)
        )

        return Promise.resolve([
            pid in existing_ids for pid in product_ids
        ])
