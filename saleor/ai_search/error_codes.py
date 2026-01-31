"""Error codes for AI Search operations."""

from enum import Enum


class AISearchErrorCode(Enum):
    """Error codes for AI search operations.

    Following constitution pattern (Section 8.4).
    """

    AI_SERVICE_UNAVAILABLE = "ai_service_unavailable"
    EMBEDDING_GENERATION_FAILED = "embedding_generation_failed"
    INVALID_QUERY = "invalid_query"
    QUERY_TOO_LONG = "query_too_long"
    NO_EMBEDDINGS_AVAILABLE = "no_embeddings_available"
    PERSONALIZATION_DISABLED = "personalization_disabled"
    CHANNEL_REQUIRED = "channel_required"
    PRODUCT_NOT_FOUND = "product_not_found"
    RATE_LIMITED = "rate_limited"
    INVALID_CONFIGURATION = "invalid_configuration"
    VECTOR_DIMENSION_MISMATCH = "vector_dimension_mismatch"


class RecommendationErrorCode(Enum):
    """Error codes for recommendation operations."""

    INSUFFICIENT_DATA = "insufficient_data"
    USER_NOT_FOUND = "user_not_found"
    PRODUCT_NOT_FOUND = "product_not_found"
    NO_PURCHASE_HISTORY = "no_purchase_history"
    PERSONALIZATION_DISABLED = "personalization_disabled"
