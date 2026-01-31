"""GraphQL resolvers for AI Search."""

import logging
from typing import TYPE_CHECKING

from saleor.graphql.ai_search.enums import RecommendationType, SuggestionType
from saleor.graphql.ai_search.types.search import (
    AISearchResult,
    AISearchResultConnection,
    AISearchResultEdge,
    AISearchSuggestion,
    ExtractedAttribute,
    PageInfo,
    ParsedSearchIntent,
    PriceConstraint,
)
from saleor.graphql.ai_search.types.recommendations import (
    FrequentlyBoughtTogetherConnection,
    FrequentlyBoughtTogetherEdge,
    Recommendation,
)
from saleor.graphql.ai_search.enums import PriceConstraintType

if TYPE_CHECKING:
    from saleor.channel.models import Channel
    from saleor.product.models import Product

logger = logging.getLogger(__name__)


def resolve_ai_search(
    info,
    query: str,
    channel: str,
    first: int = 20,
    after: str | None = None,
    min_relevance: float = 0.5,
    include_explanations: bool = False,
):
    """Resolve AI search query.

    Args:
        info: GraphQL resolve info
        query: Search query string
        channel: Channel slug
        first: Number of results
        after: Pagination cursor
        min_relevance: Minimum relevance score
        include_explanations: Whether to include explanations

    Returns:
        AISearchResultConnection
    """
    from saleor.ai_search.search import ai_search_products

    # Get user from context if authenticated
    user = info.context.user if hasattr(info.context, "user") else None
    if user and not user.is_authenticated:
        user = None

    # Perform search
    response = ai_search_products(
        query=query,
        channel_slug=channel,
        user=user,
        limit=first,
        min_relevance=min_relevance,
        include_explanations=include_explanations,
    )

    # Build edges
    edges = []
    for i, result in enumerate(response.results):
        cursor = f"cursor_{i}"  # Simple cursor for now
        edges.append(
            AISearchResultEdge(
                node=AISearchResult(
                    product=result.product,
                    relevance_score=result.relevance_score,
                    explanation=result.explanation.text if result.explanation else None,
                    matched_requirements=result.matched_requirements,
                ),
                cursor=cursor,
            )
        )

    # Build parsed intent
    parsed_intent = None
    if response.parsed_intent:
        intent = response.parsed_intent
        parsed_intent = ParsedSearchIntent(
            inferred_category=intent.inferred_category,
            extracted_attributes=[
                ExtractedAttribute(
                    name=attr.get("name", ""),
                    value=attr.get("value", ""),
                    confidence=attr.get("confidence", 0.0),
                )
                for attr in intent.extracted_attributes
            ],
            price_constraint=_build_price_constraint(intent.price_constraint),
            occasion=intent.occasion,
            confidence=intent.confidence,
        )

    return AISearchResultConnection(
        edges=edges,
        page_info=PageInfo(
            has_next_page=len(response.results) >= first,
            has_previous_page=after is not None,
            start_cursor=edges[0].cursor if edges else None,
            end_cursor=edges[-1].cursor if edges else None,
        ),
        total_count=response.total_count,
        used_ai_search=response.used_ai_search,
        fallback_used=response.fallback_used,
        suggested_refinements=response.suggested_refinements,
        parsed_intent=parsed_intent,
        response_time_ms=response.response_time_ms,
    )


def _build_price_constraint(constraint_dict: dict | None) -> PriceConstraint | None:
    """Build PriceConstraint from dict."""
    if not constraint_dict:
        return None

    constraint_type = constraint_dict.get("type", "").upper()
    try:
        price_type = PriceConstraintType.get(constraint_type)
    except Exception:
        return None

    return PriceConstraint(
        type=price_type,
        value=constraint_dict.get("value", 0),
        max_value=constraint_dict.get("maxValue"),
    )


def resolve_ai_search_suggestions(
    info,
    query: str,
    channel: str,
    limit: int = 5,
) -> list[AISearchSuggestion]:
    """Resolve search suggestions.

    Args:
        info: GraphQL resolve info
        query: Current search query
        channel: Channel slug
        limit: Maximum suggestions

    Returns:
        List of AISearchSuggestion
    """
    from saleor.ai_search.intent import parse_query_intent

    # Parse intent to understand the query
    intent = parse_query_intent(query)

    suggestions = []

    # Add refinement suggestions
    if not intent.extracted_attributes:
        suggestions.append(
            AISearchSuggestion(
                text=f"{query} in blue",
                type=SuggestionType.REFINEMENT,
            )
        )

    if not intent.price_constraint:
        suggestions.append(
            AISearchSuggestion(
                text=f"{query} under $50",
                type=SuggestionType.REFINEMENT,
            )
        )

    # Add alternative suggestions
    suggestions.append(
        AISearchSuggestion(
            text=f"best {query}",
            type=SuggestionType.ALTERNATIVE,
        )
    )

    return suggestions[:limit]


def resolve_similar_products(
    product: "Product",
    info,
    channel: str,
    first: int = 10,
    min_similarity: float = 0.7,
):
    """Resolve similar products for a product.

    Args:
        product: Source product
        info: GraphQL resolve info
        channel: Channel slug
        first: Number of results
        min_similarity: Minimum similarity score

    Returns:
        ProductCountableConnection
    """
    from saleor.channel.models import Channel as ChannelModel
    from saleor.ai_search.recommendations import RecommendationEngine

    try:
        channel_obj = ChannelModel.objects.get(slug=channel)
    except ChannelModel.DoesNotExist:
        return []

    engine = RecommendationEngine()
    results = engine.get_similar_products(
        product=product,
        channel=channel_obj,
        limit=first,
        min_similarity=min_similarity,
    )

    # Return just the products (for ProductCountableConnection)
    return [r.product for r in results]


def resolve_frequently_bought_together(
    product: "Product",
    info,
    channel: str,
    first: int = 5,
):
    """Resolve frequently bought together products.

    Args:
        product: Source product
        info: GraphQL resolve info
        channel: Channel slug
        first: Number of results

    Returns:
        FrequentlyBoughtTogetherConnection
    """
    from saleor.channel.models import Channel as ChannelModel
    from saleor.ai_search.recommendations import RecommendationEngine

    try:
        channel_obj = ChannelModel.objects.get(slug=channel)
    except ChannelModel.DoesNotExist:
        return FrequentlyBoughtTogetherConnection(
            edges=[],
            page_info=PageInfo(
                has_next_page=False,
                has_previous_page=False,
                start_cursor=None,
                end_cursor=None,
            ),
        )

    engine = RecommendationEngine()
    results = engine.get_frequently_bought_together(
        product=product,
        channel=channel_obj,
        limit=first,
    )

    edges = []
    for i, result in enumerate(results):
        edges.append(
            FrequentlyBoughtTogetherEdge(
                node=result.product,
                cursor=f"fbt_{i}",
                co_occurrence_count=result.co_occurrence_count,
                confidence=result.confidence,
            )
        )

    return FrequentlyBoughtTogetherConnection(
        edges=edges,
        page_info=PageInfo(
            has_next_page=False,
            has_previous_page=False,
            start_cursor=edges[0].cursor if edges else None,
            end_cursor=edges[-1].cursor if edges else None,
        ),
    )


def resolve_personalized_recommendations(
    user,
    info,
    channel: str,
    recommendation_type: str,
    first: int = 10,
) -> list[Recommendation]:
    """Resolve personalized recommendations for a user.

    Args:
        user: User to get recommendations for
        info: GraphQL resolve info
        channel: Channel slug
        recommendation_type: Type of recommendation
        first: Number of results

    Returns:
        List of Recommendation
    """
    from saleor.channel.models import Channel as ChannelModel
    from saleor.ai_search.recommendations import RecommendationEngine

    try:
        channel_obj = ChannelModel.objects.get(slug=channel)
    except ChannelModel.DoesNotExist:
        return []

    engine = RecommendationEngine()

    # Map GraphQL enum to internal type
    type_mapping = {
        "BASED_ON_STYLE": "based_on_style",
        "NEW_FOR_YOU": "new_for_you",
        "CONTINUE_SHOPPING": "continue_shopping",
        "TRENDING_FOR_YOU": "trending_for_you",
    }
    internal_type = type_mapping.get(recommendation_type, "based_on_style")

    results = engine.get_personalized_recommendations(
        user=user,
        channel=channel_obj,
        recommendation_type=internal_type,
        limit=first,
    )

    return [
        Recommendation(
            product=r.product,
            score=r.score,
            reason=r.reason,
        )
        for r in results
    ]


def resolve_user_search_preferences(user, info):
    """Resolve user's search preferences.

    Args:
        user: User to get preferences for
        info: GraphQL resolve info

    Returns:
        UserSearchPreference or None
    """
    from saleor.ai_search.models import UserSearchPreference

    try:
        return UserSearchPreference.objects.get(user=user)
    except UserSearchPreference.DoesNotExist:
        return None
