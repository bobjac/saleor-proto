"""
AI-Powered Product Search & Recommendations.

This app provides:
- Natural language product search using AI embeddings
- Semantic similarity matching
- Personalized product recommendations
- "Frequently Bought Together" suggestions
- Graceful fallback to traditional search
"""

__version__ = "1.0.0"

# Default embedding dimensions (OpenAI text-embedding-ada-002)
DEFAULT_EMBEDDING_DIMENSIONS = 1536

# Search configuration defaults
DEFAULT_MIN_RELEVANCE_SCORE = 0.5
DEFAULT_FALLBACK_THRESHOLD = 0.3
DEFAULT_SEARCH_LIMIT = 20

# Recommendation configuration defaults
DEFAULT_SIMILAR_PRODUCTS_LIMIT = 10
DEFAULT_MIN_SIMILARITY_SCORE = 0.7
DEFAULT_FREQUENTLY_BOUGHT_LIMIT = 5

# Embedding batch sizes
DEFAULT_EMBEDDING_BATCH_SIZE = 100
PRODUCTS_BATCH_SIZE = 100

# Cache TTL defaults (seconds)
SEARCH_CACHE_TTL = 300
EMBEDDING_CACHE_TTL = 3600
RECOMMENDATION_CACHE_TTL = 600
