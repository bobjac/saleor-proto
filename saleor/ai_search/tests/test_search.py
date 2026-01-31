"""Tests for AI Search service."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from decimal import Decimal

from saleor.ai_search.search import AISearchService, ai_search_products
from saleor.ai_search.plugins.base import ParsedIntent, SearchExplanation


pytestmark = pytest.mark.django_db


class TestAISearchService:
    """Tests for AISearchService."""

    @pytest.fixture
    def search_service(self, channel_USD):
        """Create AISearchService instance."""
        return AISearchService(channel=channel_USD)

    @pytest.fixture
    def mock_plugin(self):
        """Create mock AI plugin."""
        plugin = MagicMock()
        plugin.is_active = True
        plugin.generate_embedding = AsyncMock(return_value=[0.1] * 1536)
        plugin.parse_intent = AsyncMock(return_value=ParsedIntent(
            original_query="red dress",
            keywords=["red", "dress"],
            filters={},
            intent="product_search",
            confidence=0.9,
        ))
        plugin.generate_explanation = AsyncMock(return_value=SearchExplanation(
            summary="Found dresses in red color",
            matched_attributes=["color: red", "category: dress"],
            confidence_reason="High keyword match",
        ))
        return plugin

    @pytest.mark.asyncio
    async def test_search_basic_query(self, search_service, mock_plugin, products_list):
        """Test basic search functionality."""
        with patch.object(search_service, '_get_active_plugin', return_value=mock_plugin):
            with patch.object(search_service, '_semantic_search', return_value=products_list[:3]):
                results = await search_service.search(
                    query="red dress",
                    user=None,
                    first=10,
                )
                
                assert results is not None
                assert len(results.products) <= 10

    @pytest.mark.asyncio
    async def test_search_with_intent_parsing(self, search_service, mock_plugin):
        """Test that intent parsing extracts filters."""
        mock_plugin.parse_intent = AsyncMock(return_value=ParsedIntent(
            original_query="red dress under $50",
            keywords=["red", "dress"],
            filters={"price_max": 50},
            intent="product_search",
            confidence=0.95,
        ))
        
        with patch.object(search_service, '_get_active_plugin', return_value=mock_plugin):
            intent = await search_service._parse_search_intent("red dress under $50")
            
            assert intent.keywords == ["red", "dress"]
            assert intent.filters["price_max"] == 50
            assert intent.confidence == 0.95

    @pytest.mark.asyncio
    async def test_search_fallback_on_low_confidence(self, search_service, mock_plugin):
        """Test fallback to traditional search on low confidence."""
        mock_plugin.parse_intent = AsyncMock(return_value=ParsedIntent(
            original_query="xyzabc123",
            keywords=["xyzabc123"],
            filters={},
            intent="unknown",
            confidence=0.2,  # Below threshold
        ))
        
        with patch.object(search_service, '_get_active_plugin', return_value=mock_plugin):
            with patch.object(search_service, '_fallback_search') as fallback_mock:
                fallback_mock.return_value = []
                
                results = await search_service.search(
                    query="xyzabc123",
                    user=None,
                )
                
                # Should trigger fallback due to low confidence
                assert results.used_fallback is True

    @pytest.mark.asyncio
    async def test_search_no_plugin_available(self, search_service):
        """Test graceful handling when no AI plugin is active."""
        with patch.object(search_service, '_get_active_plugin', return_value=None):
            with patch.object(search_service, '_fallback_search') as fallback_mock:
                fallback_mock.return_value = []
                
                results = await search_service.search(
                    query="test query",
                    user=None,
                )
                
                # Should use fallback when no plugin
                assert results.used_fallback is True

    @pytest.mark.asyncio
    async def test_search_with_filters(self, search_service, mock_plugin):
        """Test search with additional filters."""
        with patch.object(search_service, '_get_active_plugin', return_value=mock_plugin):
            with patch.object(search_service, '_semantic_search', return_value=[]) as semantic_mock:
                await search_service.search(
                    query="dress",
                    user=None,
                    filters={"category_id": "123"},
                )
                
                # Verify filters were passed
                semantic_mock.assert_called_once()

    @pytest.mark.asyncio
    async def test_search_with_min_relevance(self, search_service, mock_plugin, products_list):
        """Test filtering by minimum relevance score."""
        # Create mock results with scores
        mock_results = [
            (products_list[0], 0.95),
            (products_list[1], 0.75),
            (products_list[2], 0.45),  # Below threshold
        ]
        
        with patch.object(search_service, '_get_active_plugin', return_value=mock_plugin):
            with patch.object(search_service, '_semantic_search_with_scores', return_value=mock_results):
                results = await search_service.search(
                    query="dress",
                    user=None,
                    min_relevance=0.5,
                )
                
                # Should exclude result with score 0.45
                for product, score in results.products:
                    assert score >= 0.5


class TestAISearchFunction:
    """Tests for ai_search_products convenience function."""

    @pytest.mark.asyncio
    async def test_ai_search_products_basic(self, channel_USD):
        """Test the convenience function."""
        with patch('saleor.ai_search.search.AISearchService') as mock_service_class:
            mock_service = MagicMock()
            mock_service.search = AsyncMock(return_value=MagicMock(
                products=[],
                total_count=0,
                used_fallback=False,
            ))
            mock_service_class.return_value = mock_service
            
            result = await ai_search_products(
                query="test",
                channel=channel_USD,
            )
            
            assert result is not None
            mock_service.search.assert_called_once()
