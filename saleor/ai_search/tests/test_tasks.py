"""Tests for AI Search background tasks."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from celery.exceptions import Retry

from saleor.ai_search.tasks import (
    batch_generate_embeddings_task,
    compute_user_style_embedding_task,
    generate_product_embedding_task,
    update_co_occurrences_task,
)


pytestmark = pytest.mark.django_db


class TestGenerateProductEmbeddingTask:
    """Tests for generate_product_embedding_task."""

    def test_generate_embedding_success(self, product, channel_USD):
        """Test successful embedding generation."""
        with patch('saleor.ai_search.tasks.EmbeddingService') as mock_service_class:
            mock_service = MagicMock()
            mock_service.generate_embedding = AsyncMock(return_value=MagicMock())
            mock_service_class.return_value = mock_service
            
            generate_product_embedding_task(product.pk, channel_USD.pk)
            
            mock_service.generate_embedding.assert_called_once()

    def test_generate_embedding_product_not_found(self, channel_USD):
        """Test handling of non-existent product."""
        with patch('saleor.ai_search.tasks.EmbeddingService'):
            # Should not raise, just log warning
            generate_product_embedding_task(99999, channel_USD.pk)

    def test_generate_embedding_retry_on_rate_limit(self, product, channel_USD):
        """Test retry on API rate limit."""
        with patch('saleor.ai_search.tasks.EmbeddingService') as mock_service_class:
            mock_service = MagicMock()
            mock_service.generate_embedding = AsyncMock(
                side_effect=Exception("Rate limit exceeded")
            )
            mock_service_class.return_value = mock_service
            
            with pytest.raises(Exception):
                generate_product_embedding_task.apply(
                    args=[product.pk, channel_USD.pk]
                )


class TestBatchGenerateEmbeddingsTask:
    """Tests for batch_generate_embeddings_task."""

    def test_batch_generate_success(self, products_list, channel_USD, embedding_job):
        """Test successful batch embedding generation."""
        product_ids = [p.pk for p in products_list[:5]]
        
        with patch('saleor.ai_search.tasks.EmbeddingService') as mock_service_class:
            mock_service = MagicMock()
            mock_service.generate_embeddings_batch = AsyncMock(
                return_value=([], [])  # No errors
            )
            mock_service_class.return_value = mock_service
            
            batch_generate_embeddings_task(
                product_ids, channel_USD.pk, embedding_job.pk
            )
            
            mock_service.generate_embeddings_batch.assert_called_once()

    def test_batch_generate_updates_job_status(
        self, products_list, channel_USD, embedding_job
    ):
        """Test that job status is updated after batch processing."""
        product_ids = [p.pk for p in products_list[:5]]
        
        with patch('saleor.ai_search.tasks.EmbeddingService') as mock_service_class:
            mock_service = MagicMock()
            mock_service.generate_embeddings_batch = AsyncMock(
                return_value=([MagicMock()] * 5, [])
            )
            mock_service_class.return_value = mock_service
            
            batch_generate_embeddings_task(
                product_ids, channel_USD.pk, embedding_job.pk
            )
            
            embedding_job.refresh_from_db()
            assert embedding_job.processed_products == 5


class TestUpdateCoOccurrencesTask:
    """Tests for update_co_occurrences_task."""

    def test_update_co_occurrences(self, products_list, channel_USD):
        """Test co-occurrence update from order."""
        product_ids = [p.pk for p in products_list[:3]]
        
        with patch('saleor.ai_search.tasks.RecommendationEngine') as mock_engine_class:
            mock_engine = MagicMock()
            mock_engine_class.return_value = mock_engine
            
            update_co_occurrences_task(product_ids, channel_USD.pk)
            
            mock_engine.update_co_occurrences.assert_called_once()

    def test_update_co_occurrences_single_product(self, product, channel_USD):
        """Test that single product orders are skipped."""
        with patch('saleor.ai_search.tasks.RecommendationEngine') as mock_engine_class:
            mock_engine = MagicMock()
            mock_engine_class.return_value = mock_engine
            
            # Single product - no co-occurrences to update
            update_co_occurrences_task([product.pk], channel_USD.pk)
            
            # Should not call update since no pairs
            mock_engine.update_co_occurrences.assert_not_called()


class TestComputeUserStyleEmbeddingTask:
    """Tests for compute_user_style_embedding_task."""

    def test_compute_style_embedding(self, customer_user):
        """Test user style embedding computation."""
        with patch('saleor.ai_search.tasks.RecommendationEngine') as mock_engine_class:
            mock_engine = MagicMock()
            mock_engine.compute_user_style_embedding = MagicMock(
                return_value=[0.1] * 1536
            )
            mock_engine_class.return_value = mock_engine
            
            compute_user_style_embedding_task(customer_user.pk)
            
            mock_engine.compute_user_style_embedding.assert_called_once()

    def test_compute_style_embedding_user_not_found(self):
        """Test handling of non-existent user."""
        with patch('saleor.ai_search.tasks.RecommendationEngine'):
            # Should not raise
            compute_user_style_embedding_task(99999)
