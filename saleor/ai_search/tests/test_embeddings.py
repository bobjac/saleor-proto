"""Tests for embedding service."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import hashlib

from saleor.ai_search import DEFAULT_EMBEDDING_DIMENSIONS
from saleor.ai_search.embeddings import EmbeddingService
from saleor.ai_search.models import ProductEmbedding


pytestmark = pytest.mark.django_db


class TestEmbeddingService:
    """Tests for EmbeddingService."""

    @pytest.fixture
    def embedding_service(self, channel_USD):
        """Create EmbeddingService instance."""
        return EmbeddingService(channel=channel_USD)

    @pytest.fixture
    def mock_plugin(self):
        """Create mock AI plugin for embeddings."""
        plugin = MagicMock()
        plugin.is_active = True
        plugin.generate_embedding = AsyncMock(
            return_value=[0.1] * DEFAULT_EMBEDDING_DIMENSIONS
        )
        plugin.generate_embeddings_batch = AsyncMock(
            return_value=[[0.1] * DEFAULT_EMBEDDING_DIMENSIONS] * 5
        )
        return plugin

    def test_compute_text_hash(self, embedding_service):
        """Test text hash computation is deterministic."""
        text = "Red cotton dress with floral pattern"
        
        hash1 = embedding_service._compute_text_hash(text)
        hash2 = embedding_service._compute_text_hash(text)
        
        assert hash1 == hash2
        assert len(hash1) == 64  # SHA-256 hex length

    def test_compute_text_hash_different_text(self, embedding_service):
        """Test different texts produce different hashes."""
        hash1 = embedding_service._compute_text_hash("Red dress")
        hash2 = embedding_service._compute_text_hash("Blue dress")
        
        assert hash1 != hash2

    def test_prepare_product_text(self, embedding_service, product):
        """Test product text preparation for embedding."""
        text = embedding_service._prepare_product_text(product)
        
        assert isinstance(text, str)
        assert len(text) > 0
        # Should include product name
        assert product.name.lower() in text.lower()

    @pytest.mark.asyncio
    async def test_generate_embedding_creates_record(
        self, embedding_service, mock_plugin, product, channel_USD
    ):
        """Test that generating embedding creates database record."""
        with patch.object(embedding_service, '_get_active_plugin', return_value=mock_plugin):
            embedding = await embedding_service.generate_embedding(product)
            
            assert embedding is not None
            
            # Verify record in database
            db_embedding = ProductEmbedding.objects.get(
                product=product, channel=channel_USD
            )
            assert db_embedding is not None
            assert len(db_embedding.embedding) == DEFAULT_EMBEDDING_DIMENSIONS

    @pytest.mark.asyncio
    async def test_generate_embedding_updates_existing(
        self, embedding_service, mock_plugin, product_embedding
    ):
        """Test that regenerating updates existing record."""
        original_hash = product_embedding.text_hash
        
        with patch.object(embedding_service, '_get_active_plugin', return_value=mock_plugin):
            # Force regeneration
            with patch.object(embedding_service, '_compute_text_hash', return_value="new_hash"):
                await embedding_service.generate_embedding(
                    product_embedding.product, force=True
                )
        
        product_embedding.refresh_from_db()
        assert product_embedding.text_hash == "new_hash"

    @pytest.mark.asyncio
    async def test_skip_unchanged_embedding(
        self, embedding_service, mock_plugin, product_embedding, product
    ):
        """Test that unchanged products don't regenerate embeddings."""
        # Set hash to match current
        current_hash = embedding_service._compute_text_hash(
            embedding_service._prepare_product_text(product)
        )
        product_embedding.text_hash = current_hash
        product_embedding.save()
        
        with patch.object(embedding_service, '_get_active_plugin', return_value=mock_plugin):
            result = await embedding_service.generate_embedding(product, force=False)
            
            # Should return existing without calling plugin
            mock_plugin.generate_embedding.assert_not_called()
            assert result == product_embedding

    @pytest.mark.asyncio
    async def test_batch_generate_embeddings(
        self, embedding_service, mock_plugin, products_list, channel_USD
    ):
        """Test batch embedding generation."""
        products = products_list[:5]
        
        mock_plugin.generate_embeddings_batch = AsyncMock(
            return_value=[[0.1 + i * 0.01] * DEFAULT_EMBEDDING_DIMENSIONS for i in range(5)]
        )
        
        with patch.object(embedding_service, '_get_active_plugin', return_value=mock_plugin):
            results = await embedding_service.generate_embeddings_batch(products)
            
            assert len(results) == 5
            
            # Verify all records created
            for product in products:
                assert ProductEmbedding.objects.filter(
                    product=product, channel=channel_USD
                ).exists()

    @pytest.mark.asyncio
    async def test_batch_handles_partial_failure(
        self, embedding_service, mock_plugin, products_list
    ):
        """Test batch processing continues on individual failures."""
        products = products_list[:3]
        
        # First call succeeds, second fails, third succeeds
        mock_plugin.generate_embedding = AsyncMock(
            side_effect=[
                [0.1] * DEFAULT_EMBEDDING_DIMENSIONS,
                Exception("API Error"),
                [0.3] * DEFAULT_EMBEDDING_DIMENSIONS,
            ]
        )
        
        with patch.object(embedding_service, '_get_active_plugin', return_value=mock_plugin):
            results, errors = await embedding_service.generate_embeddings_batch(
                products, continue_on_error=True
            )
            
            assert len(results) == 2  # Two succeeded
            assert len(errors) == 1  # One failed

    def test_get_embedding_for_product(self, embedding_service, product_embedding, product):
        """Test retrieving existing embedding."""
        retrieved = embedding_service.get_embedding(product)
        
        assert retrieved is not None
        assert retrieved.pk == product_embedding.pk

    def test_get_embedding_returns_none_for_missing(self, embedding_service, product):
        """Test that missing embedding returns None."""
        # Ensure no embedding exists
        ProductEmbedding.objects.filter(product=product).delete()
        
        retrieved = embedding_service.get_embedding(product)
        
        assert retrieved is None

    def test_needs_update_detects_changes(self, embedding_service, product_embedding, product):
        """Test change detection for product updates."""
        # Modify product
        product.name = "Completely Different Product Name"
        product.save()
        
        # Hash should no longer match
        needs_update = embedding_service.needs_update(product)
        
        assert needs_update is True

    def test_needs_update_false_for_unchanged(self, embedding_service, product_embedding, product):
        """Test no update needed for unchanged product."""
        # Set hash to current
        current_hash = embedding_service._compute_text_hash(
            embedding_service._prepare_product_text(product)
        )
        product_embedding.text_hash = current_hash
        product_embedding.save()
        
        needs_update = embedding_service.needs_update(product)
        
        assert needs_update is False
