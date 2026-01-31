"""DataLoaders for recommendations."""

from collections.abc import Iterable

from promise import Promise
from promise.dataloader import DataLoader

from saleor.ai_search.models import ProductCoOccurrence


class FrequentlyBoughtTogetherLoader(DataLoader):
    """DataLoader for frequently bought together products."""

    context_key = "frequently_bought_together_loader"

    def __init__(self, context, channel_id: int):
        """Initialize loader.

        Args:
            context: GraphQL context
            channel_id: Channel ID for filtering
        """
        self.context = context
        self.channel_id = channel_id
        super().__init__()

    def batch_load_fn(self, product_ids: Iterable[int]) -> Promise:
        """Load co-occurrence data for products.

        Args:
            product_ids: Iterable of product IDs

        Returns:
            Promise resolving to lists of co-occurrence records
        """
        from django.db.models import Q

        product_ids = list(product_ids)

        # Fetch co-occurrences for all products
        co_occurrences = ProductCoOccurrence.objects.filter(
            Q(product_a_id__in=product_ids) | Q(product_b_id__in=product_ids),
            channel_id=self.channel_id,
        ).select_related("product_a", "product_b").order_by("-confidence_score")

        # Build lookup map
        # Key is source product, value is list of (other_product, co_occurrence)
        co_map = {pid: [] for pid in product_ids}

        for co in co_occurrences:
            if co.product_a_id in product_ids:
                co_map[co.product_a_id].append({
                    "product": co.product_b,
                    "count": co.occurrence_count,
                    "confidence": co.confidence_score,
                })
            if co.product_b_id in product_ids:
                co_map[co.product_b_id].append({
                    "product": co.product_a,
                    "count": co.occurrence_count,
                    "confidence": co.confidence_score,
                })

        return Promise.resolve([co_map[pid] for pid in product_ids])


class SimilarProductsLoader(DataLoader):
    """DataLoader for similar products based on embeddings."""

    context_key = "similar_products_loader"

    def __init__(self, context, channel_id: int, limit: int = 5):
        """Initialize loader.

        Args:
            context: GraphQL context
            channel_id: Channel ID for filtering
            limit: Maximum similar products per source
        """
        self.context = context
        self.channel_id = channel_id
        self.limit = limit
        super().__init__()

    def batch_load_fn(self, product_ids: Iterable[int]) -> Promise:
        """Load similar products for multiple source products.

        Note: This is a simplified implementation. For production,
        consider using pgvector's nearest neighbor search.

        Args:
            product_ids: Iterable of product IDs

        Returns:
            Promise resolving to lists of similar products
        """
        from saleor.product.models import Product
        from saleor.ai_search.models import ProductEmbedding
        from saleor.ai_search.utils.vector import cosine_similarity

        product_ids = list(product_ids)

        # Get embeddings for source products
        source_embeddings = {
            e.product_id: e.embedding
            for e in ProductEmbedding.objects.filter(product_id__in=product_ids)
        }

        # Get all product embeddings in channel
        channel_products = Product.objects.filter(
            channel_listings__channel_id=self.channel_id,
            channel_listings__is_published=True,
            embedding__isnull=False,
        ).exclude(id__in=product_ids).select_related("embedding")

        # Calculate similarities for each source product
        results = {pid: [] for pid in product_ids}

        for source_pid in product_ids:
            if source_pid not in source_embeddings:
                continue

            source_emb = source_embeddings[source_pid]
            similarities = []

            for product in channel_products:
                try:
                    sim = cosine_similarity(source_emb, product.embedding.embedding)
                    similarities.append((product, sim))
                except Exception:
                    continue

            # Sort by similarity and take top N
            similarities.sort(key=lambda x: x[1], reverse=True)
            results[source_pid] = [
                {"product": p, "similarity": s}
                for p, s in similarities[:self.limit]
                if s >= 0.7  # Min similarity threshold
            ]

        return Promise.resolve([results[pid] for pid in product_ids])
