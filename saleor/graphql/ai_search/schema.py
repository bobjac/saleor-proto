"""GraphQL schema for AI-Powered Search & Recommendations.

Defines queries and mutations for:
- Natural language AI search
- Similar products
- Frequently bought together
- Personalized recommendations
- Search preferences management
"""

import graphene

from saleor.graphql.ai_search.enums import RecommendationType
from saleor.graphql.ai_search.mutations import (
    AccountResetSearchPreferences,
    AccountUpdateSearchPreferences,
    ProductRegenerateEmbedding,
)
from saleor.graphql.ai_search.resolvers import (
    resolve_ai_search,
    resolve_ai_search_suggestions,
    resolve_frequently_bought_together,
    resolve_personalized_recommendations,
    resolve_similar_products,
    resolve_user_search_preferences,
)
from saleor.graphql.ai_search.types import (
    AISearchResultConnection,
    AISearchSuggestion,
    FrequentlyBoughtTogetherConnection,
    Recommendation,
    UserSearchPreference,
)
from saleor.graphql.product.filters import ProductFilterInput


class AISearchQueries(graphene.ObjectType):
    """AI Search query definitions."""

    ai_search = graphene.Field(
        AISearchResultConnection,
        query=graphene.String(
            required=True,
            description="Natural language search query (max 500 characters).",
        ),
        channel=graphene.String(
            required=True,
            description="Channel slug for product availability.",
        ),
        first=graphene.Int(
            default_value=20,
            description="Number of results to return.",
        ),
        after=graphene.String(
            description="Cursor for pagination.",
        ),
        filter=ProductFilterInput(
            description="Optional filters to apply.",
        ),
        min_relevance=graphene.Float(
            default_value=0.5,
            description="Minimum relevance score (0.0-1.0).",
        ),
        include_explanations=graphene.Boolean(
            default_value=False,
            description="Include explanation for why products matched.",
        ),
        description=(
            "Search products using natural language AI-powered search. "
            "Falls back to traditional search if AI confidence is low."
        ),
    )

    ai_search_suggestions = graphene.List(
        graphene.NonNull(AISearchSuggestion),
        query=graphene.String(
            required=True,
            description="Current search query.",
        ),
        channel=graphene.String(
            required=True,
            description="Channel slug.",
        ),
        limit=graphene.Int(
            default_value=5,
            description="Number of suggestions.",
        ),
        description="Get search refinement suggestions based on current query.",
    )

    @staticmethod
    def resolve_ai_search(root, info, **kwargs):
        """Resolve AI search query."""
        return resolve_ai_search(info, **kwargs)

    @staticmethod
    def resolve_ai_search_suggestions(root, info, **kwargs):
        """Resolve search suggestions."""
        return resolve_ai_search_suggestions(info, **kwargs)


class ProductAISearchExtensions(graphene.ObjectType):
    """Extensions to Product type for AI search features."""

    similar_products = graphene.Field(
        "saleor.graphql.product.types.ProductCountableConnection",
        channel=graphene.String(
            required=True,
            description="Channel slug.",
        ),
        first=graphene.Int(
            default_value=10,
            description="Number of similar products.",
        ),
        min_similarity=graphene.Float(
            default_value=0.7,
            description="Minimum similarity score (0.0-1.0).",
        ),
        description="Get products similar to this one based on semantic similarity.",
    )

    frequently_bought_together = graphene.Field(
        FrequentlyBoughtTogetherConnection,
        channel=graphene.String(
            required=True,
            description="Channel slug.",
        ),
        first=graphene.Int(
            default_value=5,
            description="Number of recommendations.",
        ),
        description="Get products frequently bought together with this one.",
    )

    @staticmethod
    def resolve_similar_products(product, info, **kwargs):
        """Resolve similar products."""
        return resolve_similar_products(product, info, **kwargs)

    @staticmethod
    def resolve_frequently_bought_together(product, info, **kwargs):
        """Resolve frequently bought together."""
        return resolve_frequently_bought_together(product, info, **kwargs)


class UserAISearchExtensions(graphene.ObjectType):
    """Extensions to User type for AI search features."""

    recommendations = graphene.List(
        graphene.NonNull(Recommendation),
        channel=graphene.String(
            required=True,
            description="Channel slug.",
        ),
        type=RecommendationType(
            required=True,
            description="Type of recommendations.",
        ),
        first=graphene.Int(
            default_value=10,
            description="Number of recommendations.",
        ),
        description="Get personalized product recommendations for the user.",
    )

    search_preferences = graphene.Field(
        UserSearchPreference,
        description="User's search preference settings.",
    )

    @staticmethod
    def resolve_recommendations(user, info, **kwargs):
        """Resolve personalized recommendations."""
        return resolve_personalized_recommendations(user, info, **kwargs)

    @staticmethod
    def resolve_search_preferences(user, info):
        """Resolve user search preferences."""
        return resolve_user_search_preferences(user, info)


class AISearchMutations(graphene.ObjectType):
    """AI Search mutation definitions."""

    account_update_search_preferences = AccountUpdateSearchPreferences.Field(
        description="Update user's search preferences for personalization."
    )

    account_reset_search_preferences = AccountResetSearchPreferences.Field(
        description="Reset user's search preferences to defaults."
    )

    product_regenerate_embedding = ProductRegenerateEmbedding.Field(
        description="Force regenerate embedding for a product (admin only)."
    )
