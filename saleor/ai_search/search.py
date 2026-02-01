"""AI-powered search service.

Provides semantic search using embeddings with fallback to traditional search.
"""

import logging
import time
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from django.conf import settings
from django.contrib.postgres.search import SearchQuery, SearchRank
from django.db.models import F, Q

from saleor.ai_search import (
    DEFAULT_FALLBACK_THRESHOLD,
    DEFAULT_MIN_RELEVANCE_SCORE,
    DEFAULT_SEARCH_LIMIT,
)
from saleor.ai_search.models import ProductEmbedding, SearchQuery as SearchQueryModel
from saleor.ai_search.plugins.base import AISearchPlugin, ParsedIntent, SearchExplanation
from saleor.ai_search.utils.vector import cosine_similarity

if TYPE_CHECKING:
    from django.db.models import QuerySet
    from saleor.channel.models import Channel
    from saleor.product.models import Product
    from saleor.account.models import User

logger = logging.getLogger(__name__)


@dataclass
class AISearchResult:
    """Single search result with relevance information."""

    product: "Product"
    relevance_score: float
    explanation: SearchExplanation | None = None
    matched_requirements: list[str] = field(default_factory=list)


@dataclass
class AISearchResponse:
    """Complete search response."""

    results: list[AISearchResult]
    total_count: int
    used_ai_search: bool
    fallback_used: bool
    parsed_intent: ParsedIntent | None
    suggested_refinements: list[str]
    query_id: str | None = None
    response_time_ms: int = 0


class AISearchService:
    """Service for AI-powered product search.

    Features:
    - Semantic search using embeddings
    - Query intent parsing
    - Relevance scoring and ranking
    - Graceful fallback to traditional search
    - Search result explanations
    """

    def __init__(
        self,
        plugin: AISearchPlugin,
        fallback_threshold: float = DEFAULT_FALLBACK_THRESHOLD,
    ):
        """Initialize AI search service.

        Args:
            plugin: AI search plugin for embeddings and parsing
            fallback_threshold: Minimum confidence to use AI search
        """
        self.plugin = plugin
        self.fallback_threshold = fallback_threshold

    def search(
        self,
        query: str,
        channel: "Channel",
        user: "User | None" = None,
        limit: int = DEFAULT_SEARCH_LIMIT,
        min_relevance: float = DEFAULT_MIN_RELEVANCE_SCORE,
        include_explanations: bool = False,
        base_queryset: "QuerySet | None" = None,
    ) -> AISearchResponse:
        """Perform AI-powered product search.

        Args:
            query: Natural language search query
            channel: Channel for product availability
            user: Optional user for personalization
            limit: Maximum results to return
            min_relevance: Minimum relevance score (0-1)
            include_explanations: Whether to generate explanations
            base_queryset: Optional base queryset to filter

        Returns:
            AISearchResponse with results and metadata
        """
        start_time = time.time()
        query = query.strip()

        # Validate query
        if not query:
            return self._empty_response()

        if len(query) > 500:
            query = query[:500]

        try:
            # Parse search intent
            parsed_intent = self.plugin.parse_search_intent(query)

            # Check if we should use AI search
            if parsed_intent.confidence < self.fallback_threshold:
                logger.info(
                    f"Low intent confidence ({parsed_intent.confidence}), using fallback"
                )
                return self._fallback_search(
                    query=query,
                    channel=channel,
                    user=user,
                    limit=limit,
                    base_queryset=base_queryset,
                    parsed_intent=parsed_intent,
                )

            # Generate query embedding
            query_embedding = self.plugin.generate_embedding(query)

            # Perform semantic search
            results = self._semantic_search(
                query_embedding=query_embedding.embedding,
                channel=channel,
                limit=limit * 2,  # Get extra for filtering
                min_relevance=min_relevance,
                base_queryset=base_queryset,
            )

            # Filter and rank results
            results = results[:limit]

            # Generate explanations if requested
            if include_explanations:
                results = self._add_explanations(query, results)

            # Generate refinement suggestions
            refinements = self._generate_refinements(query, parsed_intent, results)

            # Calculate response time
            response_time_ms = int((time.time() - start_time) * 1000)

            # Log search query
            query_id = self._log_search(
                query=query,
                channel=channel,
                user=user,
                result_count=len(results),
                used_ai_search=True,
                fallback_used=False,
                parsed_intent=parsed_intent,
                response_time_ms=response_time_ms,
                query_embedding=query_embedding.embedding,
            )

            return AISearchResponse(
                results=results,
                total_count=len(results),
                used_ai_search=True,
                fallback_used=False,
                parsed_intent=parsed_intent,
                suggested_refinements=refinements,
                query_id=query_id,
                response_time_ms=response_time_ms,
            )

        except Exception as e:
            logger.error(f"AI search error: {e}")
            # Fallback to traditional search on any error
            return self._fallback_search(
                query=query,
                channel=channel,
                user=user,
                limit=limit,
                base_queryset=base_queryset,
                parsed_intent=None,
            )

    def _semantic_search(
        self,
        query_embedding: list[float],
        channel: "Channel",
        limit: int,
        min_relevance: float,
        base_queryset: "QuerySet | None" = None,
    ) -> list[AISearchResult]:
        """Perform semantic search using embeddings.

        Args:
            query_embedding: Query vector embedding
            channel: Channel for filtering
            limit: Maximum results
            min_relevance: Minimum similarity score
            base_queryset: Optional base queryset

        Returns:
            List of AISearchResult sorted by relevance
        """
        from saleor.product.models import Product

        # Get products with embeddings
        db_conn = getattr(settings, "DATABASE_CONNECTION_REPLICA_NAME", "default")

        # Start with base queryset or all products
        if base_queryset is not None:
            products_qs = base_queryset
        else:
            products_qs = Product.objects.using(db_conn)

        # Filter by channel availability
        products_qs = products_qs.filter(
            channel_listings__channel=channel,
            channel_listings__is_published=True,
        )

        # Get products that have embeddings
        products_with_embeddings = products_qs.filter(
            embedding__isnull=False
        ).select_related("embedding", "category").prefetch_related(
            "channel_listings",
            "variants",
        )

        # Calculate similarity scores
        results = []
        for product in products_with_embeddings:
            try:
                product_embedding = product.embedding.embedding
                similarity = cosine_similarity(query_embedding, product_embedding)

                if similarity >= min_relevance:
                    results.append(
                        AISearchResult(
                            product=product,
                            relevance_score=similarity,
                        )
                    )
            except Exception as e:
                logger.warning(f"Error calculating similarity for product {product.id}: {e}")
                continue

        # Sort by relevance
        results.sort(key=lambda r: r.relevance_score, reverse=True)

        return results[:limit]

    def _fallback_search(
        self,
        query: str,
        channel: "Channel",
        user: "User | None",
        limit: int,
        base_queryset: "QuerySet | None",
        parsed_intent: ParsedIntent | None,
    ) -> AISearchResponse:
        """Fall back to traditional PostgreSQL search.

        Uses Saleor's existing search_vector field with full-text search.

        Args:
            query: Search query
            channel: Channel for filtering
            user: Optional user
            limit: Maximum results
            base_queryset: Optional base queryset
            parsed_intent: Parsed intent if available

        Returns:
            AISearchResponse with fallback results
        """
        start_time = time.time()
        from saleor.product.models import Product

        db_conn = getattr(settings, "DATABASE_CONNECTION_REPLICA_NAME", "default")

        # Start with base queryset or all products
        if base_queryset is not None:
            qs = base_queryset.using(db_conn)
        else:
            qs = Product.objects.using(db_conn)

        # Filter by channel
        qs = qs.filter(
            channel_listings__channel=channel,
            channel_listings__is_published=True,
        )

        # Simple keyword search using icontains instead of full-text search
        # This avoids the need for PostgreSQL full-text search extensions
        keywords = query.lower().split()
        if keywords:
            from django.db.models import Q
            q_objects = Q()
            for keyword in keywords:
                q_objects |= Q(name__icontains=keyword)
                q_objects |= Q(description__icontains=keyword)
                q_objects |= Q(search_document__icontains=keyword)
            qs = qs.filter(q_objects)

        # Get results
        products = list(qs.select_related("category")[:limit])

        results = [
            AISearchResult(
                product=product,
                relevance_score=0.5,  # Default score for simple keyword search
            )
            for product in products
        ]

        response_time_ms = int((time.time() - start_time) * 1000)

        # Log search
        self._log_search(
            query=query,
            channel=channel,
            user=user,
            result_count=len(results),
            used_ai_search=False,
            fallback_used=True,
            parsed_intent=parsed_intent,
            response_time_ms=response_time_ms,
        )

        return AISearchResponse(
            results=results,
            total_count=len(results),
            used_ai_search=False,
            fallback_used=True,
            parsed_intent=parsed_intent,
            suggested_refinements=[],
            response_time_ms=response_time_ms,
        )

    def _add_explanations(
        self,
        query: str,
        results: list[AISearchResult],
    ) -> list[AISearchResult]:
        """Add explanations to search results.

        Args:
            query: Original search query
            results: Search results to add explanations to

        Returns:
            Results with explanations added
        """
        # Only generate explanations for top results (expensive operation)
        top_results = results[:5]

        for result in top_results:
            try:
                explanation = self.plugin.generate_explanation(
                    query=query,
                    product=result.product,
                    relevance_score=result.relevance_score,
                )
                result.explanation = explanation
                result.matched_requirements = explanation.matched_requirements
            except Exception as e:
                logger.warning(f"Failed to generate explanation: {e}")

        return results

    def _generate_refinements(
        self,
        query: str,
        parsed_intent: ParsedIntent,
        results: list[AISearchResult],
    ) -> list[str]:
        """Generate search refinement suggestions.

        Args:
            query: Original query
            parsed_intent: Parsed intent
            results: Search results

        Returns:
            List of refinement suggestions
        """
        refinements = []

        # Suggest adding filters based on common attributes
        if results:
            # Analyze result categories
            categories = set()
            for result in results[:10]:
                if result.product.category:
                    categories.add(result.product.category.name)

            if len(categories) > 1:
                for cat in list(categories)[:3]:
                    refinements.append(f"Show only {cat}")

        # Suggest price filtering if not already specified
        if not parsed_intent.price_constraint:
            refinements.append("Show options under $50")
            refinements.append("Show premium options")

        # Suggest attribute refinements
        if parsed_intent.extracted_attributes:
            attrs = [a["name"] for a in parsed_intent.extracted_attributes]
            if "color" not in attrs:
                refinements.append("Show different colors")
            if "size" not in attrs:
                refinements.append("Show available sizes")

        return refinements[:5]

    def _log_search(
        self,
        query: str,
        channel: "Channel",
        user: "User | None",
        result_count: int,
        used_ai_search: bool,
        fallback_used: bool,
        parsed_intent: ParsedIntent | None,
        response_time_ms: int,
        query_embedding: list[float] | None = None,
    ) -> str | None:
        """Log search query for analytics.

        Args:
            query: Search query text
            channel: Channel
            user: User if authenticated
            result_count: Number of results
            used_ai_search: Whether AI search was used
            fallback_used: Whether fallback was triggered
            parsed_intent: Parsed intent
            response_time_ms: Response time
            query_embedding: Query embedding if generated

        Returns:
            Search query ID or None
        """
        try:
            search_query = SearchQueryModel.objects.create(
                query_text=query,
                query_embedding=query_embedding,
                user=user,
                channel=channel,
                result_count=result_count,
                used_ai_search=used_ai_search,
                fallback_used=fallback_used,
                ai_confidence=parsed_intent.confidence if parsed_intent else None,
                parsed_intent=parsed_intent.raw_response if parsed_intent else None,
                response_time_ms=response_time_ms,
            )
            return str(search_query.id)
        except Exception as e:
            logger.warning(f"Failed to log search query: {e}")
            return None

    def _empty_response(self) -> AISearchResponse:
        """Return empty search response."""
        return AISearchResponse(
            results=[],
            total_count=0,
            used_ai_search=False,
            fallback_used=False,
            parsed_intent=None,
            suggested_refinements=[],
        )


def ai_search_products(
    query: str,
    channel_slug: str,
    user: "User | None" = None,
    limit: int = DEFAULT_SEARCH_LIMIT,
    min_relevance: float = DEFAULT_MIN_RELEVANCE_SCORE,
    include_explanations: bool = False,
) -> AISearchResponse:
    """Convenience function for AI-powered product search.

    This is the main entry point for AI search functionality.

    Args:
        query: Natural language search query
        channel_slug: Channel slug for product availability
        user: Optional user for personalization
        limit: Maximum results to return
        min_relevance: Minimum relevance score (0-1)
        include_explanations: Whether to generate explanations

    Returns:
        AISearchResponse with results and metadata
    """
    from saleor.channel.models import Channel
    from saleor.ai_search.embeddings import _get_default_plugin

    # Get channel
    try:
        channel = Channel.objects.get(slug=channel_slug)
    except Channel.DoesNotExist:
        logger.error(f"Channel not found: {channel_slug}")
        return AISearchResponse(
            results=[],
            total_count=0,
            used_ai_search=False,
            fallback_used=False,
            parsed_intent=None,
            suggested_refinements=[],
        )

    # Get plugin and create service
    try:
        plugin = _get_default_plugin()
    except Exception as e:
        logger.error(f"Failed to get AI plugin: {e}")
        # Return fallback-only service
        return _fallback_only_search(query, channel, user, limit)

    service = AISearchService(plugin)

    return service.search(
        query=query,
        channel=channel,
        user=user,
        limit=limit,
        min_relevance=min_relevance,
        include_explanations=include_explanations,
    )


def _fallback_only_search(
    query: str,
    channel: "Channel",
    user: "User | None",
    limit: int,
) -> AISearchResponse:
    """Perform fallback search when AI is unavailable."""
    from saleor.product.models import Product
    from django.db.models import Q

    db_conn = getattr(settings, "DATABASE_CONNECTION_REPLICA_NAME", "default")

    qs = Product.objects.using(db_conn).filter(
        channel_listings__channel=channel,
        channel_listings__is_published=True,
    )

    # Simple keyword search using icontains instead of full-text search
    # This avoids the need for PostgreSQL full-text search extensions
    keywords = query.lower().split()
    if keywords:
        q_objects = Q()
        for keyword in keywords:
            q_objects |= Q(name__icontains=keyword)
            q_objects |= Q(description__icontains=keyword)
            q_objects |= Q(search_document__icontains=keyword)
        qs = qs.filter(q_objects)

    products = list(qs.select_related("category")[:limit])

    results = [
        AISearchResult(
            product=product,
            relevance_score=0.5,  # Default score for simple keyword search
        )
        for product in products
    ]

    return AISearchResponse(
        results=results,
        total_count=len(results),
        used_ai_search=False,
        fallback_used=True,
        parsed_intent=None,
        suggested_refinements=[],
    )
