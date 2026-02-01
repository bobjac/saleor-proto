"""Azure OpenAI plugin implementation for AI Search."""

import json
import logging
from typing import TYPE_CHECKING

from .base import (
    AISearchError,
    AISearchPlugin,
    AISearchPluginConfig,
    EmbeddingResult,
    ParsedIntent,
    SearchExplanation,
)

if TYPE_CHECKING:
    from saleor.product.models import Product

logger = logging.getLogger(__name__)

# Intent parsing system prompt
INTENT_PARSING_PROMPT = """You are an e-commerce search intent parser. Analyze the user's search query and extract structured information.

Return a JSON object with these fields:
- inferredCategory: The product category they're looking for (or null)
- extractedAttributes: Array of {name, value, confidence} for attributes like color, size, material, style
- priceConstraint: Object with {type: "under"|"around"|"over"|"between", value: number, maxValue?: number} or null
- occasion: The use case or occasion mentioned (or null)
- confidence: Overall confidence score 0-1

Examples:
Query: "red running shoes under $150"
Result: {"inferredCategory": "Athletic Footwear > Running Shoes", "extractedAttributes": [{"name": "color", "value": "red", "confidence": 0.95}], "priceConstraint": {"type": "under", "value": 150}, "occasion": "running", "confidence": 0.9}

Query: "gift for 16 year old who likes art"
Result: {"inferredCategory": "Gifts", "extractedAttributes": [{"name": "age_group", "value": "teenager", "confidence": 0.85}, {"name": "interest", "value": "art", "confidence": 0.9}], "priceConstraint": null, "occasion": "gift", "confidence": 0.8}
"""

EXPLANATION_PROMPT = """You are helping explain why a product was recommended for a search query.

Write a brief, helpful explanation (1-2 sentences) for why this product matches the query.
Also list the specific requirements from the query that this product satisfies.

Query: {query}
Product Name: {product_name}
Product Description: {product_description}
Relevance Score: {relevance_score:.0%}

Return JSON: {{"explanation": "...", "matchedRequirements": ["requirement1", "requirement2"]}}
"""


class AzureOpenAISearchPlugin(AISearchPlugin):
    """Azure OpenAI implementation for AI Search.

    Uses Azure OpenAI Service for:
    - Embedding generation via text-embedding-3-large
    - Intent parsing via GPT-4
    - Explanation generation via GPT-4

    Supports both API key and Azure AD (DefaultAzureCredential) authentication.
    """

    PLUGIN_ID = "ai_search.azure_openai"
    PLUGIN_NAME = "Azure OpenAI Search"
    PLUGIN_DESCRIPTION = "AI-powered search using Azure OpenAI Service"

    def __init__(self, config: AISearchPluginConfig):
        """Initialize Azure OpenAI plugin.

        Args:
            config: Plugin configuration with Azure-specific settings
        """
        super().__init__(config)
        self._client = None
        self._token_provider = None

    def _get_token_provider(self):
        """Get Azure AD token provider for authentication."""
        if self._token_provider is None:
            try:
                from azure.identity import DefaultAzureCredential, get_bearer_token_provider

                credential = DefaultAzureCredential()
                self._token_provider = get_bearer_token_provider(
                    credential, "https://cognitiveservices.azure.com/.default"
                )
            except ImportError:
                raise AISearchError(
                    "azure-identity package not installed. Run: pip install azure-identity",
                    code="missing_dependency",
                )
        return self._token_provider

    @property
    def client(self):
        """Lazy-load Azure OpenAI client."""
        if self._client is None:
            try:
                from openai import AzureOpenAI

                if self.config.use_azure_ad:
                    # Use Azure AD authentication (DefaultAzureCredential)
                    self._client = AzureOpenAI(
                        azure_ad_token_provider=self._get_token_provider(),
                        api_version=self.config.api_version or "2024-02-01",
                        azure_endpoint=self.config.endpoint,
                        timeout=self.config.timeout_seconds,
                        max_retries=self.config.max_retries,
                    )
                    logger.info("Azure OpenAI client initialized with Azure AD authentication")
                else:
                    # Use API key authentication
                    self._client = AzureOpenAI(
                        api_key=self.config.api_key,
                        api_version=self.config.api_version or "2024-02-01",
                        azure_endpoint=self.config.endpoint,
                        timeout=self.config.timeout_seconds,
                        max_retries=self.config.max_retries,
                    )
                    logger.info("Azure OpenAI client initialized with API key authentication")
            except ImportError:
                raise AISearchError(
                    "openai package not installed. Run: pip install openai",
                    code="missing_dependency",
                )
        return self._client

    def generate_embedding(self, text: str) -> EmbeddingResult:
        """Generate embedding vector for text using Azure OpenAI.

        Args:
            text: Text to embed

        Returns:
            EmbeddingResult with vector and metadata
        """
        try:
            response = self.client.embeddings.create(
                input=text,
                model=self.config.embedding_model,
            )

            embedding = response.data[0].embedding
            usage = response.usage.total_tokens if response.usage else 0

            return EmbeddingResult(
                embedding=embedding,
                model=self.config.embedding_model,
                usage_tokens=usage,
            )

        except Exception as e:
            logger.error(f"Azure OpenAI embedding error: {e}")
            raise AISearchError(
                f"Failed to generate embedding: {str(e)}",
                code="embedding_generation_failed",
                details={"original_error": str(e)},
            )

    def generate_embeddings_batch(
        self, texts: list[str]
    ) -> list[EmbeddingResult]:
        """Generate embeddings for multiple texts in batch.

        Azure OpenAI supports batch embedding requests.

        Args:
            texts: List of texts to embed

        Returns:
            List of EmbeddingResult objects
        """
        if not texts:
            return []

        try:
            response = self.client.embeddings.create(
                input=texts,
                model=self.config.embedding_model,
            )

            results = []
            for item in response.data:
                results.append(
                    EmbeddingResult(
                        embedding=item.embedding,
                        model=self.config.embedding_model,
                        usage_tokens=0,  # Total tokens shared across batch
                    )
                )

            return results

        except Exception as e:
            logger.error(f"Azure OpenAI batch embedding error: {e}")
            raise AISearchError(
                f"Failed to generate batch embeddings: {str(e)}",
                code="embedding_generation_failed",
                details={"original_error": str(e), "batch_size": len(texts)},
            )

    def parse_search_intent(self, query: str) -> ParsedIntent:
        """Parse search intent from natural language query.

        Uses GPT-4 to extract structured intent from the query.

        Args:
            query: Natural language search query

        Returns:
            ParsedIntent with extracted information
        """
        try:
            response = self.client.chat.completions.create(
                model=self.config.chat_model,
                messages=[
                    {"role": "system", "content": INTENT_PARSING_PROMPT},
                    {"role": "user", "content": f"Query: {query}"},
                ],
                temperature=0.1,  # Low temperature for consistent parsing
                max_tokens=500,
                response_format={"type": "json_object"},
            )

            result_text = response.choices[0].message.content
            result = json.loads(result_text)

            return ParsedIntent(
                inferred_category=result.get("inferredCategory"),
                extracted_attributes=result.get("extractedAttributes", []),
                price_constraint=result.get("priceConstraint"),
                occasion=result.get("occasion"),
                confidence=result.get("confidence", 0.5),
                raw_response=result,
            )

        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse intent JSON: {e}")
            return ParsedIntent(confidence=0.0)
        except Exception as e:
            logger.error(f"Azure OpenAI intent parsing error: {e}")
            # Return empty intent on error (graceful degradation)
            return ParsedIntent(confidence=0.0)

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
        try:
            prompt = EXPLANATION_PROMPT.format(
                query=query,
                product_name=product.name,
                product_description=(product.description_plaintext or "")[:500],
                relevance_score=relevance_score,
            )

            response = self.client.chat.completions.create(
                model=self.config.chat_model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=200,
                response_format={"type": "json_object"},
            )

            result_text = response.choices[0].message.content
            result = json.loads(result_text)

            return SearchExplanation(
                text=result.get("explanation", "Matches your search criteria"),
                matched_requirements=result.get("matchedRequirements", []),
                confidence=relevance_score,
            )

        except Exception as e:
            logger.warning(f"Failed to generate explanation: {e}")
            # Return generic explanation on error
            return SearchExplanation(
                text=f"Matches your search with {relevance_score:.0%} relevance",
                matched_requirements=[],
                confidence=relevance_score,
            )

    def is_available(self) -> bool:
        """Check if Azure OpenAI is properly configured.

        Returns True if:
        - Using Azure AD auth: endpoint is configured
        - Using API key auth: both api_key and endpoint are configured
        """
        if self.config.use_azure_ad:
            return bool(self.config.endpoint)
        return bool(self.config.api_key and self.config.endpoint)
