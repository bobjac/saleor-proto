"""GraphQL enums for AI Search."""

import graphene


class AISearchErrorCode(graphene.Enum):
    """Error codes for AI search operations."""

    AI_SERVICE_UNAVAILABLE = "ai_service_unavailable"
    EMBEDDING_GENERATION_FAILED = "embedding_generation_failed"
    INVALID_QUERY = "invalid_query"
    QUERY_TOO_LONG = "query_too_long"
    NO_EMBEDDINGS_AVAILABLE = "no_embeddings_available"
    PERSONALIZATION_DISABLED = "personalization_disabled"
    CHANNEL_REQUIRED = "channel_required"
    PRODUCT_NOT_FOUND = "product_not_found"
    RATE_LIMITED = "rate_limited"


class RecommendationType(graphene.Enum):
    """Types of personalized recommendations."""

    BASED_ON_STYLE = "based_on_style"
    NEW_FOR_YOU = "new_for_you"
    CONTINUE_SHOPPING = "continue_shopping"
    TRENDING_FOR_YOU = "trending_for_you"


class PriceConstraintType(graphene.Enum):
    """Types of price constraints in search."""

    UNDER = "under"
    AROUND = "around"
    OVER = "over"
    BETWEEN = "between"


class SuggestionType(graphene.Enum):
    """Types of search suggestions."""

    REFINEMENT = "refinement"
    ALTERNATIVE = "alternative"
    BROADER = "broader"
    NARROWER = "narrower"
