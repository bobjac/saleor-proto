"""Django signals for AI Search.

Connects to product lifecycle events to trigger embedding updates.
"""

import logging

from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

logger = logging.getLogger(__name__)


def connect_signals():
    """Connect all AI search signals.

    Called from apps.py ready() method.
    """
    # Signals are connected via decorators below
    pass


@receiver(post_save, sender="product.Product")
def product_saved_handler(sender, instance, created, **kwargs):
    """Handle product save to trigger embedding update.

    Args:
        sender: Model class
        instance: Product instance
        created: Whether this is a new product
        **kwargs: Additional signal arguments
    """
    from saleor.ai_search.tasks import generate_product_embedding_task

    # Queue embedding generation task
    # Use delay to run asynchronously via Celery
    try:
        generate_product_embedding_task.delay(instance.id)
        logger.debug(f"Queued embedding generation for product {instance.id}")
    except Exception as e:
        # Don't fail product save if task queueing fails
        logger.warning(f"Failed to queue embedding task for product {instance.id}: {e}")


@receiver(post_delete, sender="product.Product")
def product_deleted_handler(sender, instance, **kwargs):
    """Handle product deletion to clean up embedding.

    Args:
        sender: Model class
        instance: Product instance
        **kwargs: Additional signal arguments
    """
    from saleor.ai_search.models import ProductEmbedding

    # Delete associated embedding
    try:
        ProductEmbedding.objects.filter(product_id=instance.id).delete()
        logger.debug(f"Deleted embedding for product {instance.id}")
    except Exception as e:
        logger.warning(f"Failed to delete embedding for product {instance.id}: {e}")


@receiver(post_save, sender="order.Order")
def order_completed_handler(sender, instance, created, **kwargs):
    """Handle order completion to update user style and co-occurrences.

    Only triggers for new orders that are completed.

    Args:
        sender: Model class
        instance: Order instance
        created: Whether this is a new order
        **kwargs: Additional signal arguments
    """
    # Only process new orders or status changes to completed statuses
    if not instance.user:
        return

    # Check if order is in a completed state
    completed_statuses = {"fulfilled", "partially_fulfilled"}
    if instance.status not in completed_statuses:
        return

    from saleor.ai_search.tasks import compute_user_style_embedding_task

    try:
        # Queue style embedding update for the user
        compute_user_style_embedding_task.delay(instance.user.id)
        logger.debug(f"Queued style embedding update for user {instance.user.id}")
    except Exception as e:
        logger.warning(f"Failed to queue style embedding task: {e}")
