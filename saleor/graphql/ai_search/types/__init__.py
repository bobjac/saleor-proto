"""GraphQL types for AI Search."""

from .search import (
    AISearchError,
    AISearchResult,
    AISearchResultConnection,
    AISearchResultEdge,
    AISearchSuggestion,
    ExtractedAttribute,
    ParsedSearchIntent,
    PriceConstraint,
)
from .recommendations import (
    FrequentlyBoughtTogetherConnection,
    FrequentlyBoughtTogetherEdge,
    Recommendation,
)
from .preferences import (
    PriceRange,
    UserSearchPreference,
)

__all__ = [
    # Search types
    "AISearchError",
    "AISearchResult",
    "AISearchResultConnection",
    "AISearchResultEdge",
    "AISearchSuggestion",
    "ExtractedAttribute",
    "ParsedSearchIntent",
    "PriceConstraint",
    # Recommendation types
    "FrequentlyBoughtTogetherConnection",
    "FrequentlyBoughtTogetherEdge",
    "Recommendation",
    # Preference types
    "PriceRange",
    "UserSearchPreference",
]
