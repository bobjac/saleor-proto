"""Embedding service for AI Search.

Handles generation, storage, and retrieval of product embeddings.
"""

import logging
from dataclasses import dataclass
from typing import TYPE_CHECKING

from django.conf import settings
from django.db import transaction

from saleor.ai_search import DEFAULT_EMBEDDING_BATCH_SIZE
from saleor.ai_search.models import EmbeddingJob, ProductEmbedding
from saleor.ai_search.plugins.base import AISearchPlugin, AISearchError
from saleor.ai_search.utils.text import build_product_search_text, hash_text

if TYPE_CHECKING:
    from saleor.product.models import Product

logger = logging.getLogger(__name__)


@dataclass
class EmbeddingInfo:
    """Information about a product embedding."""

    product_id: int
    embedding: list[float]
    model: str
    version: str
    is_fresh: bool


class EmbeddingService:
    """Service for managing product embeddings.

    Handles:
    - Generating embeddings for products
    - Batch processing for efficiency
    - Change detection to avoid unnecessary regeneration
    - Storage and retrieval from database
    """

    def __init__(self, plugin: AISearchPlugin):
        """Initialize embedding service.

        Args:
            plugin: AI search plugin to use for embedding generation
        """
        self.plugin = plugin

    def get_embedding(self, product: "Product") -> EmbeddingInfo | None:
        """Get embedding for a single product.

        Returns existing embedding if fresh, otherwise regenerates.

        Args:
            product: Product to get embedding for

        Returns:
            EmbeddingInfo or None if generation fails
        """
        try:
            existing = ProductEmbedding.objects.get(product=product)

            # Check if embedding is still fresh
            current_hash = hash_text(build_product_search_text(product))
            if existing.source_text_hash == current_hash:
                return EmbeddingInfo(
                    product_id=product.id,
                    embedding=existing.embedding,
                    model=existing.embedding_model,
                    version=existing.embedding_version,
                    is_fresh=True,
                )

        except ProductEmbedding.DoesNotExist:
            pass

        # Generate new embedding
        return self.generate_embedding(product)

    def generate_embedding(self, product: "Product") -> EmbeddingInfo | None:
        """Generate and store embedding for a product.

        Args:
            product: Product to generate embedding for

        Returns:
            EmbeddingInfo or None if generation fails
        """
        try:
            # Build search text
            text = build_product_search_text(product)
            if not text:
                logger.warning(f"No text content for product {product.id}")
                return None

            text_hash = hash_text(text)

            # Generate embedding
            result = self.plugin.generate_embedding(text)

            # Store embedding
            embedding, created = ProductEmbedding.objects.update_or_create(
                product=product,
                defaults={
                    "embedding": result.embedding,
                    "embedding_model": result.model,
                    "embedding_version": self.plugin.get_model_version(),
                    "dimensions": len(result.embedding),
                    "source_text_hash": text_hash,
                },
            )

            logger.info(
                f"{'Created' if created else 'Updated'} embedding for product {product.id}"
            )

            return EmbeddingInfo(
                product_id=product.id,
                embedding=result.embedding,
                model=result.model,
                version=self.plugin.get_model_version(),
                is_fresh=True,
            )

        except AISearchError as e:
            logger.error(f"Failed to generate embedding for product {product.id}: {e}")
            return None

    def generate_embeddings_batch(
        self,
        products: list["Product"],
        batch_size: int = DEFAULT_EMBEDDING_BATCH_SIZE,
    ) -> list[EmbeddingInfo]:
        """Generate embeddings for multiple products in batch.

        More efficient than generating one at a time.

        Args:
            products: List of products to generate embeddings for
            batch_size: Number of products to process per API call

        Returns:
            List of successfully generated EmbeddingInfo objects
        """
        results = []

        # Process in batches
        for i in range(0, len(products), batch_size):
            batch = products[i:i + batch_size]
            batch_results = self._process_batch(batch)
            results.extend(batch_results)

        return results

    def _process_batch(self, products: list["Product"]) -> list[EmbeddingInfo]:
        """Process a batch of products for embedding generation.

        Args:
            products: Batch of products

        Returns:
            List of generated embeddings
        """
        # Build texts and track which products have content
        texts = []
        products_with_text = []

        for product in products:
            text = build_product_search_text(product)
            if text:
                texts.append(text)
                products_with_text.append(product)

        if not texts:
            return []

        try:
            # Batch generate embeddings
            embedding_results = self.plugin.generate_embeddings_batch(texts)

            results = []

            # Store results
            with transaction.atomic():
                for product, text, emb_result in zip(
                    products_with_text, texts, embedding_results
                ):
                    text_hash = hash_text(text)

                    ProductEmbedding.objects.update_or_create(
                        product=product,
                        defaults={
                            "embedding": emb_result.embedding,
                            "embedding_model": emb_result.model,
                            "embedding_version": self.plugin.get_model_version(),
                            "dimensions": len(emb_result.embedding),
                            "source_text_hash": text_hash,
                        },
                    )

                    results.append(
                        EmbeddingInfo(
                            product_id=product.id,
                            embedding=emb_result.embedding,
                            model=emb_result.model,
                            version=self.plugin.get_model_version(),
                            is_fresh=True,
                        )
                    )

            logger.info(f"Generated {len(results)} embeddings in batch")
            return results

        except AISearchError as e:
            logger.error(f"Batch embedding generation failed: {e}")
            # Fall back to individual generation
            results = []
            for product in products_with_text:
                result = self.generate_embedding(product)
                if result:
                    results.append(result)
            return results

    def needs_update(self, product: "Product") -> bool:
        """Check if a product's embedding needs to be updated.

        Args:
            product: Product to check

        Returns:
            True if embedding is missing or outdated
        """
        try:
            existing = ProductEmbedding.objects.get(product=product)
            current_hash = hash_text(build_product_search_text(product))
            return existing.source_text_hash != current_hash
        except ProductEmbedding.DoesNotExist:
            return True

    def delete_embedding(self, product: "Product") -> bool:
        """Delete embedding for a product.

        Args:
            product: Product to delete embedding for

        Returns:
            True if embedding was deleted
        """
        deleted, _ = ProductEmbedding.objects.filter(product=product).delete()
        return deleted > 0

    def get_products_needing_embeddings(
        self,
        limit: int = 100,
    ) -> list[int]:
        """Get product IDs that need embedding generation.

        Returns products that:
        - Don't have embeddings
        - Have outdated embeddings (based on search_index_dirty flag)

        Args:
            limit: Maximum number of product IDs to return

        Returns:
            List of product IDs
        """
        # Import here to avoid circular imports
        from saleor.product.models import Product

        # Get products with dirty search index (Saleor's existing flag)
        db_conn = getattr(settings, "DATABASE_CONNECTION_REPLICA_NAME", "default")

        dirty_products = (
            Product.objects.using(db_conn)
            .filter(search_index_dirty=True)
            .order_by("updated_at")
            .values_list("id", flat=True)[:limit]
        )

        # Also get products without any embedding
        products_without_embedding = (
            Product.objects.using(db_conn)
            .exclude(embedding__isnull=False)
            .order_by("created_at")
            .values_list("id", flat=True)[:limit]
        )

        # Combine and deduplicate
        all_ids = set(dirty_products) | set(products_without_embedding)
        return list(all_ids)[:limit]


def get_embedding_service(plugin: AISearchPlugin | None = None) -> EmbeddingService:
    """Factory function to get embedding service instance.

    Args:
        plugin: Optional plugin instance. If not provided,
                will try to get default from settings.

    Returns:
        EmbeddingService instance
    """
    if plugin is None:
        plugin = _get_default_plugin()
    return EmbeddingService(plugin)


def _get_default_plugin() -> AISearchPlugin:
    """Get default AI search plugin from settings.

    Returns:
        Configured AISearchPlugin instance
    """
    import os
    from saleor.ai_search.plugins.azure_openai import AzureOpenAISearchPlugin
    from saleor.ai_search.plugins.openai import OpenAISearchPlugin
    from saleor.ai_search.plugins.base import AISearchPluginConfig

    # Check for Azure OpenAI configuration first
    azure_endpoint = os.environ.get("AZURE_OPENAI_ENDPOINT")
    azure_key = os.environ.get("AZURE_OPENAI_API_KEY")
    use_azure_ad = os.environ.get("AZURE_OPENAI_USE_AD", "").lower() in ("1", "true", "yes")

    # Azure OpenAI with Azure AD authentication (no API key needed)
    if azure_endpoint and use_azure_ad:
        config = AISearchPluginConfig(
            endpoint=azure_endpoint,
            api_version=os.environ.get("AZURE_OPENAI_API_VERSION", "2024-02-01"),
            embedding_model=os.environ.get(
                "AZURE_OPENAI_DEPLOYMENT_EMBEDDING", "text-embedding-3-large"
            ),
            chat_model=os.environ.get("AZURE_OPENAI_DEPLOYMENT_CHAT", "gpt-4o"),
            use_azure_ad=True,
        )
        return AzureOpenAISearchPlugin(config)

    # Azure OpenAI with API key authentication
    if azure_endpoint and azure_key:
        config = AISearchPluginConfig(
            api_key=azure_key,
            endpoint=azure_endpoint,
            api_version=os.environ.get("AZURE_OPENAI_API_VERSION", "2024-02-01"),
            embedding_model=os.environ.get(
                "AZURE_OPENAI_DEPLOYMENT_EMBEDDING", "text-embedding-3-large"
            ),
            chat_model=os.environ.get("AZURE_OPENAI_DEPLOYMENT_CHAT", "gpt-4o"),
            use_azure_ad=False,
        )
        return AzureOpenAISearchPlugin(config)

    # Fall back to OpenAI
    openai_key = os.environ.get("OPENAI_API_KEY")
    if openai_key:
        config = AISearchPluginConfig(
            api_key=openai_key,
            embedding_model=os.environ.get(
                "OPENAI_EMBEDDING_MODEL", "text-embedding-3-large"
            ),
            chat_model=os.environ.get("OPENAI_CHAT_MODEL", "gpt-4o"),
        )
        return OpenAISearchPlugin(config)

    # No AI provider configured - raise error
    raise AISearchError(
        "No AI provider configured. Set AZURE_OPENAI_ENDPOINT with AZURE_OPENAI_USE_AD=true, "
        "or AZURE_OPENAI_ENDPOINT with AZURE_OPENAI_API_KEY, or OPENAI_API_KEY.",
        code="invalid_configuration",
    )
