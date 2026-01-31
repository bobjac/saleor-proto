"""Tests for GraphQL AI Search API."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from saleor.graphql.tests.utils import get_graphql_content


pytestmark = pytest.mark.django_db


AI_SEARCH_QUERY = """
    query AISearch($query: String!, $channel: String!, $first: Int) {
        aiSearch(query: $query, channel: $channel, first: $first) {
            edges {
                node {
                    product {
                        id
                        name
                    }
                    relevanceScore
                }
            }
            totalCount
            parsedIntent {
                keywords
                intent
                confidence
            }
            usedFallback
        }
    }
"""


SIMILAR_PRODUCTS_QUERY = """
    query SimilarProducts($productId: ID!, $channel: String!, $first: Int) {
        product(id: $productId, channel: $channel) {
            id
            similarProducts(channel: $channel, first: $first) {
                edges {
                    node {
                        id
                        name
                    }
                }
            }
        }
    }
"""


FREQUENTLY_BOUGHT_TOGETHER_QUERY = """
    query FrequentlyBoughtTogether($productId: ID!, $channel: String!) {
        product(id: $productId, channel: $channel) {
            id
            frequentlyBoughtTogether(channel: $channel, first: 5) {
                edges {
                    node {
                        product {
                            id
                            name
                        }
                        confidenceScore
                    }
                }
            }
        }
    }
"""


UPDATE_SEARCH_PREFERENCES_MUTATION = """
    mutation UpdateSearchPreferences($input: UserSearchPreferenceInput!) {
        accountUpdateSearchPreferences(input: $input) {
            user {
                id
            }
            searchPreference {
                enablePersonalization
                enableHistory
                preferredCategories
            }
            errors {
                field
                message
                code
            }
        }
    }
"""


class TestAISearchQuery:
    """Tests for AI Search GraphQL queries."""

    def test_ai_search_basic(
        self, api_client, channel_USD, products_list, product_embeddings
    ):
        """Test basic AI search query."""
        variables = {
            "query": "red dress",
            "channel": channel_USD.slug,
            "first": 10,
        }
        
        with patch('saleor.graphql.ai_search.resolvers.ai_search_products') as mock_search:
            mock_search.return_value = MagicMock(
                products=[(products_list[0], 0.95)],
                total_count=1,
                parsed_intent=MagicMock(
                    keywords=["red", "dress"],
                    intent="product_search",
                    confidence=0.9,
                ),
                used_fallback=False,
            )
            
            response = api_client.post_graphql(AI_SEARCH_QUERY, variables)
            content = get_graphql_content(response)
            
            data = content["data"]["aiSearch"]
            assert data["totalCount"] == 1
            assert data["usedFallback"] is False
            assert "red" in data["parsedIntent"]["keywords"]

    def test_ai_search_empty_results(self, api_client, channel_USD):
        """Test AI search with no results."""
        variables = {
            "query": "nonexistent product xyz123",
            "channel": channel_USD.slug,
        }
        
        with patch('saleor.graphql.ai_search.resolvers.ai_search_products') as mock_search:
            mock_search.return_value = MagicMock(
                products=[],
                total_count=0,
                parsed_intent=None,
                used_fallback=True,
            )
            
            response = api_client.post_graphql(AI_SEARCH_QUERY, variables)
            content = get_graphql_content(response)
            
            data = content["data"]["aiSearch"]
            assert data["totalCount"] == 0
            assert data["usedFallback"] is True

    def test_ai_search_query_validation(self, api_client, channel_USD):
        """Test query validation - empty query rejected."""
        variables = {
            "query": "",
            "channel": channel_USD.slug,
        }
        
        response = api_client.post_graphql(AI_SEARCH_QUERY, variables)
        content = get_graphql_content(response)
        
        # Should return error or empty results
        assert "errors" in content or content["data"]["aiSearch"]["totalCount"] == 0

    def test_ai_search_invalid_channel(self, api_client):
        """Test with invalid channel slug."""
        variables = {
            "query": "test",
            "channel": "nonexistent-channel",
        }
        
        response = api_client.post_graphql(AI_SEARCH_QUERY, variables)
        content = get_graphql_content(response)
        
        assert "errors" in content


class TestSimilarProductsQuery:
    """Tests for similar products GraphQL query."""

    def test_similar_products(
        self, api_client, channel_USD, product, product_embeddings
    ):
        """Test similar products query."""
        product_id = graphene.Node.to_global_id("Product", product.pk)
        variables = {
            "productId": product_id,
            "channel": channel_USD.slug,
            "first": 5,
        }
        
        with patch('saleor.graphql.ai_search.resolvers.resolve_similar_products') as mock:
            mock.return_value = MagicMock(edges=[])
            
            response = api_client.post_graphql(SIMILAR_PRODUCTS_QUERY, variables)
            content = get_graphql_content(response)
            
            # Just verify query executes without error
            assert "data" in content


class TestFrequentlyBoughtTogetherQuery:
    """Tests for frequently bought together GraphQL query."""

    def test_frequently_bought_together(
        self, api_client, channel_USD, product, product_co_occurrences
    ):
        """Test frequently bought together query."""
        product_id = graphene.Node.to_global_id("Product", product.pk)
        variables = {
            "productId": product_id,
            "channel": channel_USD.slug,
        }
        
        with patch('saleor.graphql.ai_search.resolvers.resolve_frequently_bought_together') as mock:
            mock.return_value = MagicMock(edges=[])
            
            response = api_client.post_graphql(FREQUENTLY_BOUGHT_TOGETHER_QUERY, variables)
            content = get_graphql_content(response)
            
            assert "data" in content


class TestSearchPreferencesMutation:
    """Tests for search preferences mutations."""

    def test_update_search_preferences(self, user_api_client, customer_user):
        """Test updating search preferences."""
        variables = {
            "input": {
                "enablePersonalization": True,
                "enableHistory": False,
                "preferredCategories": ["clothing", "shoes"],
            }
        }
        
        response = user_api_client.post_graphql(UPDATE_SEARCH_PREFERENCES_MUTATION, variables)
        content = get_graphql_content(response)
        
        data = content["data"]["accountUpdateSearchPreferences"]
        assert data["errors"] == []
        assert data["searchPreference"]["enablePersonalization"] is True
        assert data["searchPreference"]["enableHistory"] is False
        assert "clothing" in data["searchPreference"]["preferredCategories"]

    def test_update_search_preferences_anonymous(self, api_client):
        """Test anonymous user cannot update preferences."""
        variables = {
            "input": {
                "enablePersonalization": False,
            }
        }
        
        response = api_client.post_graphql(UPDATE_SEARCH_PREFERENCES_MUTATION, variables)
        content = get_graphql_content(response)
        
        # Should have authentication error
        assert "errors" in content or len(content["data"]["accountUpdateSearchPreferences"]["errors"]) > 0


# Import for ID conversion
import graphene
