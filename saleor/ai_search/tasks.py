"""Celery tasks for AI Search.

Background tasks for:
- Generating product embeddings
- Updating co-occurrence data
- Computing user style embeddings
"""

import logging
from datetime import datetime
from typing import TYPE_CHECKING

from celery import shared_task
from celery.utils.log import get_task_logger
from django.db import transaction
from django.utils import timezone

from saleor.ai_search import PRODUCTS_BATCH_SIZE

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)
task_logger = get_task_logger(__name__)


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
)
def generate_product_embedding_task(self, product_id: int):
    """Generate embedding for a single product.

    Args:
        product_id: ID of product to generate embedding for
    """
    from saleor.product.models import Product
    from saleor.ai_search.embeddings import get_embedding_service

    task_logger.info(f"Generating embedding for product {product_id}")

    try:
        product = Product.objects.get(id=product_id)
        service = get_embedding_service()
        result = service.generate_embedding(product)

        if result:
            # Clear dirty flag
            Product.objects.filter(id=product_id).update(search_index_dirty=False)
            task_logger.info(f"Successfully generated embedding for product {product_id}")
        else:
            task_logger.warning(f"No embedding generated for product {product_id}")

    except Product.DoesNotExist:
        task_logger.error(f"Product {product_id} not found")
    except Exception as e:
        task_logger.error(f"Error generating embedding for product {product_id}: {e}")
        raise self.retry(exc=e)


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=120,
)
def batch_generate_embeddings_task(self, product_ids: list[int] | None = None):
    """Generate embeddings for multiple products in batch.

    If product_ids is None, processes products marked as dirty.

    Args:
        product_ids: Optional list of product IDs to process
    """
    from saleor.product.models import Product
    from saleor.ai_search.embeddings import get_embedding_service
    from saleor.ai_search.models import EmbeddingJob

    task_logger.info(f"Starting batch embedding generation")

    # Create job record
    job = EmbeddingJob.objects.create(
        product_ids=product_ids or [],
        status=EmbeddingJob.Status.PENDING,
    )

    try:
        job.started_at = timezone.now()
        job.save(update_fields=["started_at"])

        service = get_embedding_service()

        # Get products to process
        if product_ids:
            products = list(Product.objects.filter(id__in=product_ids))
        else:
            # Get dirty products
            products = list(
                Product.objects.filter(search_index_dirty=True)
                .order_by("updated_at")[:PRODUCTS_BATCH_SIZE]
            )

        job.total_products = len(products)
        job.save(update_fields=["total_products"])

        if not products:
            task_logger.info("No products to process")
            job.status = EmbeddingJob.Status.SUCCESS
            job.completed_at = timezone.now()
            job.save(update_fields=["status", "completed_at"])
            return

        # Generate embeddings in batches
        results = service.generate_embeddings_batch(products)

        # Update dirty flags for processed products
        processed_ids = [r.product_id for r in results]
        with transaction.atomic():
            Product.objects.filter(id__in=processed_ids).update(
                search_index_dirty=False
            )

        job.processed_products = len(results)
        job.status = EmbeddingJob.Status.SUCCESS
        job.completed_at = timezone.now()
        job.save(update_fields=["processed_products", "status", "completed_at"])

        task_logger.info(
            f"Batch embedding generation complete: {len(results)}/{len(products)} products"
        )

    except Exception as e:
        task_logger.error(f"Batch embedding generation failed: {e}")
        job.status = EmbeddingJob.Status.FAILED
        job.error_message = str(e)
        job.save(update_fields=["status", "error_message"])
        raise self.retry(exc=e)


@shared_task
def update_dirty_embeddings_task():
    """Periodic task to update embeddings for dirty products.

    Should be scheduled via Celery Beat.
    """
    from saleor.product.models import Product
    from saleor.ai_search.embeddings import get_embedding_service

    task_logger.info("Starting periodic embedding update")

    try:
        service = get_embedding_service()
        product_ids = service.get_products_needing_embeddings(limit=PRODUCTS_BATCH_SIZE)

        if product_ids:
            # Trigger batch generation
            batch_generate_embeddings_task.delay(product_ids)
            task_logger.info(f"Queued {len(product_ids)} products for embedding generation")
        else:
            task_logger.info("No products need embedding updates")

    except Exception as e:
        task_logger.error(f"Periodic embedding update failed: {e}")


@shared_task
def update_co_occurrences_task(channel_slug: str):
    """Update co-occurrence data for a channel.

    Analyzes order history to compute "frequently bought together" data.

    Args:
        channel_slug: Channel to compute for
    """
    from saleor.channel.models import Channel
    from saleor.ai_search.recommendations import compute_co_occurrences

    task_logger.info(f"Updating co-occurrences for channel {channel_slug}")

    try:
        channel = Channel.objects.get(slug=channel_slug)
        compute_co_occurrences(channel)
        task_logger.info(f"Co-occurrence update complete for {channel_slug}")

    except Channel.DoesNotExist:
        task_logger.error(f"Channel not found: {channel_slug}")
    except Exception as e:
        task_logger.error(f"Co-occurrence update failed: {e}")


@shared_task
def update_all_co_occurrences_task():
    """Update co-occurrence data for all active channels.

    Should be scheduled via Celery Beat (e.g., daily).
    """
    from saleor.channel.models import Channel

    task_logger.info("Starting co-occurrence update for all channels")

    channels = Channel.objects.filter(is_active=True)
    for channel in channels:
        update_co_occurrences_task.delay(channel.slug)


@shared_task
def compute_user_style_embedding_task(user_id: int):
    """Compute style embedding for a user based on purchase history.

    Args:
        user_id: User ID
    """
    from saleor.account.models import User
    from saleor.order.models import Order
    from saleor.ai_search.models import ProductEmbedding, UserSearchPreference
    import numpy as np

    task_logger.info(f"Computing style embedding for user {user_id}")

    try:
        user = User.objects.get(id=user_id)

        # Get product IDs from user's orders
        product_ids = (
            Order.objects.filter(user=user)
            .values_list("lines__variant__product_id", flat=True)
            .distinct()
        )
        product_ids = [pid for pid in product_ids if pid is not None]

        if not product_ids:
            task_logger.info(f"No purchase history for user {user_id}")
            return

        # Get embeddings for purchased products
        embeddings = ProductEmbedding.objects.filter(
            product_id__in=product_ids
        ).values_list("embedding", flat=True)

        if not embeddings:
            task_logger.info(f"No embeddings found for user's purchases")
            return

        # Compute average embedding as style vector
        embedding_arrays = [np.array(e) for e in embeddings]
        style_embedding = np.mean(embedding_arrays, axis=0).tolist()

        # Store in user preferences
        preference, created = UserSearchPreference.objects.update_or_create(
            user=user,
            defaults={"style_embedding": style_embedding},
        )

        task_logger.info(
            f"{'Created' if created else 'Updated'} style embedding for user {user_id}"
        )

    except User.DoesNotExist:
        task_logger.error(f"User {user_id} not found")
    except Exception as e:
        task_logger.error(f"Failed to compute style embedding for user {user_id}: {e}")


@shared_task
def mark_products_for_embedding_update(product_ids: list[int]):
    """Mark products as needing embedding updates.

    Args:
        product_ids: List of product IDs to mark
    """
    from saleor.product.models import Product

    if not product_ids:
        return

    with transaction.atomic():
        Product.objects.filter(id__in=product_ids).update(search_index_dirty=True)

    task_logger.info(f"Marked {len(product_ids)} products for embedding update")


@shared_task
def cleanup_old_search_queries_task(days_to_keep: int = 90):
    """Clean up old search query logs.

    Args:
        days_to_keep: Number of days of history to retain
    """
    from saleor.ai_search.models import SearchQuery
    from datetime import timedelta

    cutoff_date = timezone.now() - timedelta(days=days_to_keep)

    deleted_count, _ = SearchQuery.objects.filter(
        created_at__lt=cutoff_date
    ).delete()

    task_logger.info(f"Deleted {deleted_count} old search queries")


@shared_task
def cleanup_orphan_embeddings_task():
    """Clean up embeddings for deleted products."""
    from saleor.ai_search.models import ProductEmbedding
    from saleor.product.models import Product

    # Find embeddings without corresponding products
    valid_product_ids = Product.objects.values_list("id", flat=True)
    orphan_embeddings = ProductEmbedding.objects.exclude(
        product_id__in=valid_product_ids
    )

    deleted_count = orphan_embeddings.count()
    orphan_embeddings.delete()

    if deleted_count:
        task_logger.info(f"Deleted {deleted_count} orphan embeddings")
