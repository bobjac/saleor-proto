"""Utility package for AI Search."""

from .text import (
    build_product_search_text,
    clean_text,
    hash_text,
    truncate_text,
)
from .vector import (
    cosine_similarity,
    normalize_vector,
)

__all__ = [
    "build_product_search_text",
    "clean_text",
    "hash_text",
    "truncate_text",
    "cosine_similarity",
    "normalize_vector",
]
