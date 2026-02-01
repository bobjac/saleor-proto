"""GraphQL types for AI Search results."""

import graphene
from graphene import relay

from saleor.graphql.ai_search.enums import (
    AISearchErrorCode,
    PriceConstraintType,
    SuggestionType,
)


class AISearchError(graphene.ObjectType):
    """Error type for AI search operations."""

    field = graphene.String(description="Name of a field that caused the error.")
    message = graphene.String(description="The error message.")
    code = graphene.Field(
        AISearchErrorCode,
        description="The error code.",
        required=True,
    )


class ExtractedAttribute(graphene.ObjectType):
    """Attribute extracted from search query."""

    name = graphene.String(required=True, description="Attribute name (e.g., 'color').")
    value = graphene.String(required=True, description="Extracted value (e.g., 'red').")
    confidence = graphene.Float(
        required=True,
        description="Confidence score for this extraction (0.0-1.0).",
    )


class PriceConstraint(graphene.ObjectType):
    """Price constraint extracted from search query."""

    type = graphene.Field(
        PriceConstraintType,
        required=True,
        description="Type of price constraint.",
    )
    value = graphene.Float(required=True, description="Primary price value.")
    max_value = graphene.Float(description="Maximum value for 'between' constraints.")


class ParsedSearchIntent(graphene.ObjectType):
    """Parsed intent from a natural language search query."""

    keywords = graphene.List(
        graphene.NonNull(graphene.String),
        required=True,
        description="Keywords extracted from the query.",
    )
    intent = graphene.String(
        description="Detected search intent (e.g., 'product_search', 'category_browse').",
    )
    inferred_category = graphene.String(
        description="Product category inferred from the query."
    )
    extracted_attributes = graphene.List(
        graphene.NonNull(ExtractedAttribute),
        required=True,
        description="Attributes extracted from the query.",
    )
    price_constraint = graphene.Field(
        PriceConstraint,
        description="Price constraints mentioned in the query.",
    )
    occasion = graphene.String(description="Occasion or use case mentioned.")
    confidence = graphene.Float(
        required=True,
        description="Overall confidence score for intent parsing (0.0-1.0).",
    )


class AISearchResult(graphene.ObjectType):
    """Single AI search result with relevance information."""

    class Meta:
        interfaces = (relay.Node,)

    product = graphene.Field(
        "saleor.graphql.product.types.ProductType",
        required=True,
        description="The matched product.",
    )
    relevance_score = graphene.Float(
        required=True,
        description="Relevance score (0.0-1.0).",
    )
    explanation = graphene.String(
        description="Explanation of why this product matched (if requested)."
    )
    matched_requirements = graphene.List(
        graphene.NonNull(graphene.String),
        required=True,
        description="Requirements from the query that this product satisfies.",
    )


class AISearchResultEdge(graphene.ObjectType):
    """Edge type for AI search result connection."""

    node = graphene.Field(
        AISearchResult,
        required=True,
        description="The search result.",
    )
    cursor = graphene.String(
        required=True,
        description="Cursor for pagination.",
    )


class PageInfo(graphene.ObjectType):
    """Pagination information."""

    has_next_page = graphene.Boolean(
        required=True,
        description="Whether there are more results after this page.",
    )
    has_previous_page = graphene.Boolean(
        required=True,
        description="Whether there are results before this page.",
    )
    start_cursor = graphene.String(description="Cursor for the first result.")
    end_cursor = graphene.String(description="Cursor for the last result.")


class AISearchResultConnection(graphene.ObjectType):
    """Connection type for AI search results."""

    edges = graphene.List(
        graphene.NonNull(AISearchResultEdge),
        required=True,
        description="List of search results.",
    )
    page_info = graphene.Field(
        PageInfo,
        required=True,
        description="Pagination information.",
    )
    total_count = graphene.Int(
        required=True,
        description="Total number of matching results.",
    )
    used_ai_search = graphene.Boolean(
        required=True,
        description="Whether AI search was used (vs fallback).",
    )
    fallback_used = graphene.Boolean(
        required=True,
        description="Whether fallback to traditional search was triggered.",
    )
    used_fallback = graphene.Boolean(
        required=True,
        description="Alias for fallback_used for backward compatibility.",
    )
    suggested_refinements = graphene.List(
        graphene.NonNull(graphene.String),
        required=True,
        description="Suggested query refinements.",
    )
    parsed_intent = graphene.Field(
        ParsedSearchIntent,
        description="Parsed intent from the search query.",
    )
    response_time_ms = graphene.Int(
        description="Search response time in milliseconds.",
    )

    @staticmethod
    def resolve_used_fallback(root, info):
        """Resolve usedFallback as alias for fallbackUsed."""
        return getattr(root, 'fallback_used', False)


class AISearchSuggestion(graphene.ObjectType):
    """Search refinement suggestion."""

    text = graphene.String(
        required=True,
        description="Suggested query text.",
    )
    type = graphene.Field(
        SuggestionType,
        required=True,
        description="Type of suggestion.",
    )
