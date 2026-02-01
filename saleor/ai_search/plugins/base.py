"""Base plugin class for AI Search providers.

Following constitution BasePlugin pattern (Section 17.5).
"""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from saleor.product.models import Product

logger = logging.getLogger(__name__)


@dataclass
class AISearchPluginConfig:
    """Configuration for AI Search plugin."""

    # Provider settings
    api_key: str = ""
    endpoint: str = ""
    api_version: str = ""
    use_azure_ad: bool = False  # Use Azure AD (DefaultAzureCredential) instead of API key

    # Model settings
    embedding_model: str = "text-embedding-ada-002"
    embedding_dimensions: int = 1536
    chat_model: str = "gpt-4"

    # Behavior settings
    timeout_seconds: int = 30
    max_retries: int = 3
    fallback_enabled: bool = True
    fallback_threshold: float = 0.3

    # Additional settings stored as dict
    extra: dict = field(default_factory=dict)


@dataclass
class EmbeddingResult:
    """Result of an embedding generation request."""

    embedding: list[float]
    model: str
    usage_tokens: int = 0


@dataclass
class ParsedIntent:
    """Parsed search intent from a query."""

    inferred_category: str | None = None
    extracted_attributes: list[dict] = field(default_factory=list)
    price_constraint: dict | None = None
    occasion: str | None = None
    confidence: float = 0.0
    raw_response: dict = field(default_factory=dict)


@dataclass
class SearchExplanation:
    """Explanation for why a product matched a query."""

    text: str
    matched_requirements: list[str]
    confidence: float


class AISearchPlugin(ABC):
    """Abstract base class for AI Search providers.

    Provides interface for:
    - Generating embeddings for products and queries
    - Parsing search intent from natural language
    - Generating explanations for search matches

    Following constitution BasePlugin pattern (Section 17.5).
    """

    PLUGIN_ID = "ai_search.base"
    PLUGIN_NAME = "AI Search (Base)"
    PLUGIN_DESCRIPTION = "Base class for AI-powered search plugins"

    def __init__(self, config: AISearchPluginConfig):
        """Initialize plugin with configuration.

        Args:
            config: Plugin configuration
        """
        self.config = config
        self.active = True

    @abstractmethod
    def generate_embedding(self, text: str) -> EmbeddingResult:
        """Generate embedding vector for text.

        Args:
            text: Text to embed

        Returns:
            EmbeddingResult with vector and metadata

        Raises:
            AISearchError: If embedding generation fails
        """
        pass

    @abstractmethod
    def generate_embeddings_batch(
        self, texts: list[str]
    ) -> list[EmbeddingResult]:
        """Generate embeddings for multiple texts in batch.

        Args:
            texts: List of texts to embed

        Returns:
            List of EmbeddingResult objects

        Raises:
            AISearchError: If embedding generation fails
        """
        pass

    @abstractmethod
    def parse_search_intent(self, query: str) -> ParsedIntent:
        """Parse search intent from natural language query.

        Extracts:
        - Inferred product category
        - Attribute filters (color, size, material, etc.)
        - Price constraints (under $X, around $X)
        - Occasion/use case

        Args:
            query: Natural language search query

        Returns:
            ParsedIntent with extracted information
        """
        pass

    @abstractmethod
    def generate_explanation(
        self,
        query: str,
        product: "Product",
        relevance_score: float,
    ) -> SearchExplanation:
        """Generate explanation for why a product matched.

        Args:
            query: Original search query
            product: Matched product
            relevance_score: Similarity score

        Returns:
            SearchExplanation with human-readable text
        """
        pass

    def is_available(self) -> bool:
        """Check if the plugin is available and configured.

        Returns:
            True if plugin is ready to use
        """
        return bool(self.config.api_key)

    def get_model_version(self) -> str:
        """Get version string for embeddings.

        Used to track when embeddings need regeneration.

        Returns:
            Version string combining model name and plugin version
        """
        return f"{self.config.embedding_model}-v1"

    # Plugin lifecycle hooks (matching constitution pattern)

    def product_created(self, product: "Product", previous_value: Any) -> Any:
        """Hook called when a product is created.

        Args:
            product: The created product
            previous_value: Value from previous plugin in chain

        Returns:
            Updated value for next plugin
        """
        logger.debug(f"Product created hook: {product.id}")
        return previous_value

    def product_updated(self, product: "Product", previous_value: Any) -> Any:
        """Hook called when a product is updated.

        Args:
            product: The updated product
            previous_value: Value from previous plugin in chain

        Returns:
            Updated value for next plugin
        """
        logger.debug(f"Product updated hook: {product.id}")
        return previous_value

    def product_deleted(self, product: "Product", previous_value: Any) -> Any:
        """Hook called when a product is deleted.

        Args:
            product: The deleted product
            previous_value: Value from previous plugin in chain

        Returns:
            Updated value for next plugin
        """
        logger.debug(f"Product deleted hook: {product.id}")
        return previous_value


class AISearchError(Exception):
    """Exception raised by AI Search plugins."""

    def __init__(
        self,
        message: str,
        code: str = "ai_search_error",
        details: dict | None = None,
    ):
        super().__init__(message)
        self.code = code
        self.details = details or {}
