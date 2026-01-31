"""Query intent parsing for AI Search.

Extracts structured information from natural language queries.
"""

import logging
import re
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class PriceConstraint:
    """Price constraint extracted from query."""

    type: str  # "under", "around", "over", "between"
    value: float
    max_value: float | None = None


@dataclass
class ExtractedAttribute:
    """Attribute extracted from query."""

    name: str
    value: str
    confidence: float


@dataclass
class QueryIntent:
    """Full intent parsed from a search query."""

    # Category/product type
    inferred_category: str | None = None
    
    # Extracted attributes
    extracted_attributes: list[ExtractedAttribute] = field(default_factory=list)
    
    # Price
    price_constraint: PriceConstraint | None = None
    
    # Context
    occasion: str | None = None
    recipient: str | None = None  # For gift searches
    
    # Quality metrics
    confidence: float = 0.0
    
    # Original raw data
    raw_response: dict = field(default_factory=dict)


class IntentParser:
    """Parser for extracting intent from search queries.

    Provides rule-based parsing as a fallback when AI parsing
    is unavailable or for simple queries.
    """

    # Common price patterns
    PRICE_PATTERNS = [
        (r"under\s*\$?(\d+(?:\.\d{2})?)", "under"),
        (r"less\s+than\s*\$?(\d+(?:\.\d{2})?)", "under"),
        (r"below\s*\$?(\d+(?:\.\d{2})?)", "under"),
        (r"around\s*\$?(\d+(?:\.\d{2})?)", "around"),
        (r"about\s*\$?(\d+(?:\.\d{2})?)", "around"),
        (r"over\s*\$?(\d+(?:\.\d{2})?)", "over"),
        (r"more\s+than\s*\$?(\d+(?:\.\d{2})?)", "over"),
        (r"above\s*\$?(\d+(?:\.\d{2})?)", "over"),
        (r"\$?(\d+(?:\.\d{2})?)\s*-\s*\$?(\d+(?:\.\d{2})?)", "between"),
        (r"between\s*\$?(\d+(?:\.\d{2})?)\s*(?:and|-)\s*\$?(\d+(?:\.\d{2})?)", "between"),
    ]

    # Common color names
    COLORS = {
        "red", "blue", "green", "yellow", "black", "white", "gray", "grey",
        "purple", "pink", "orange", "brown", "navy", "beige", "gold", "silver",
        "burgundy", "teal", "coral", "turquoise", "maroon", "olive", "cream",
    }

    # Common sizes
    SIZES = {
        "xs", "extra small", "s", "small", "m", "medium", "l", "large",
        "xl", "extra large", "xxl", "2xl", "3xl", "4xl",
    }

    # Common occasions
    OCCASIONS = {
        "wedding", "party", "casual", "formal", "work", "office", "business",
        "date", "beach", "summer", "winter", "spring", "fall", "outdoor",
        "indoor", "gym", "workout", "running", "hiking", "travel",
    }

    # Gift-related keywords
    GIFT_KEYWORDS = {
        "gift", "present", "birthday", "christmas", "anniversary",
        "gift for", "present for",
    }

    def parse(self, query: str) -> QueryIntent:
        """Parse search intent from query using rule-based approach.

        Args:
            query: Search query text

        Returns:
            QueryIntent with extracted information
        """
        query_lower = query.lower().strip()

        intent = QueryIntent()

        # Extract price constraint
        intent.price_constraint = self._extract_price(query_lower)

        # Extract colors
        colors = self._extract_colors(query_lower)
        for color in colors:
            intent.extracted_attributes.append(
                ExtractedAttribute(name="color", value=color, confidence=0.9)
            )

        # Extract sizes
        sizes = self._extract_sizes(query_lower)
        for size in sizes:
            intent.extracted_attributes.append(
                ExtractedAttribute(name="size", value=size, confidence=0.85)
            )

        # Extract occasion
        intent.occasion = self._extract_occasion(query_lower)

        # Check if gift search
        if self._is_gift_search(query_lower):
            intent.occasion = intent.occasion or "gift"
            intent.recipient = self._extract_recipient(query_lower)

        # Calculate confidence based on how much we extracted
        intent.confidence = self._calculate_confidence(intent)

        return intent

    def _extract_price(self, query: str) -> PriceConstraint | None:
        """Extract price constraint from query."""
        for pattern, constraint_type in self.PRICE_PATTERNS:
            match = re.search(pattern, query, re.IGNORECASE)
            if match:
                if constraint_type == "between":
                    return PriceConstraint(
                        type=constraint_type,
                        value=float(match.group(1)),
                        max_value=float(match.group(2)),
                    )
                else:
                    return PriceConstraint(
                        type=constraint_type,
                        value=float(match.group(1)),
                    )
        return None

    def _extract_colors(self, query: str) -> list[str]:
        """Extract color mentions from query."""
        words = set(query.split())
        return list(words & self.COLORS)

    def _extract_sizes(self, query: str) -> list[str]:
        """Extract size mentions from query."""
        found_sizes = []
        for size in self.SIZES:
            if size in query:
                found_sizes.append(size)
        return found_sizes

    def _extract_occasion(self, query: str) -> str | None:
        """Extract occasion/use case from query."""
        for occasion in self.OCCASIONS:
            if occasion in query:
                return occasion
        return None

    def _is_gift_search(self, query: str) -> bool:
        """Check if query is looking for a gift."""
        return any(kw in query for kw in self.GIFT_KEYWORDS)

    def _extract_recipient(self, query: str) -> str | None:
        """Extract gift recipient description."""
        # Common patterns: "gift for X", "for my X"
        patterns = [
            r"gift\s+for\s+(?:my\s+)?(.+?)(?:\s+who|\s+that|$)",
            r"present\s+for\s+(?:my\s+)?(.+?)(?:\s+who|\s+that|$)",
            r"for\s+my\s+(.+?)(?:\s+who|\s+that|$)",
        ]

        for pattern in patterns:
            match = re.search(pattern, query, re.IGNORECASE)
            if match:
                recipient = match.group(1).strip()
                # Clean up common endings
                recipient = re.sub(r"\s+(under|around|about|less|more|over)\s*\$?\d+.*$", "", recipient)
                if recipient:
                    return recipient

        return None

    def _calculate_confidence(self, intent: QueryIntent) -> float:
        """Calculate confidence score based on extraction results."""
        # Start with base confidence
        confidence = 0.3

        # Add for each type of extraction
        if intent.price_constraint:
            confidence += 0.15
        if intent.extracted_attributes:
            confidence += 0.1 * min(len(intent.extracted_attributes), 3)
        if intent.occasion:
            confidence += 0.1
        if intent.inferred_category:
            confidence += 0.15

        return min(confidence, 1.0)


# Global parser instance
_parser = IntentParser()


def parse_query_intent(query: str) -> QueryIntent:
    """Parse intent from search query.

    Public API for intent parsing.

    Args:
        query: Search query text

    Returns:
        QueryIntent with extracted information
    """
    return _parser.parse(query)


def extract_requirements(query: str) -> list[str]:
    """Extract discrete requirements from a search query.

    Useful for matching against product features.

    Args:
        query: Search query text

    Returns:
        List of requirement strings
    """
    intent = _parser.parse(query)
    requirements = []

    # Add attribute requirements
    for attr in intent.extracted_attributes:
        requirements.append(f"{attr.name}: {attr.value}")

    # Add price requirement
    if intent.price_constraint:
        if intent.price_constraint.type == "under":
            requirements.append(f"under ${intent.price_constraint.value}")
        elif intent.price_constraint.type == "over":
            requirements.append(f"over ${intent.price_constraint.value}")
        elif intent.price_constraint.type == "around":
            requirements.append(f"around ${intent.price_constraint.value}")
        elif intent.price_constraint.type == "between":
            requirements.append(
                f"${intent.price_constraint.value}-${intent.price_constraint.max_value}"
            )

    # Add occasion
    if intent.occasion:
        requirements.append(f"for {intent.occasion}")

    return requirements
