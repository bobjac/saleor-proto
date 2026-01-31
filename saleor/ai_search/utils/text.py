"""Text processing utilities for AI Search."""

import hashlib
import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from saleor.product.models import Product


def clean_text(text: str | None) -> str:
    """Clean and normalize text for embedding generation.

    Args:
        text: Raw text to clean

    Returns:
        Cleaned text with normalized whitespace
    """
    if not text:
        return ""

    # Remove extra whitespace
    text = re.sub(r"\s+", " ", text)
    # Remove special characters that don't add meaning
    text = re.sub(r"[^\w\s\-.,;:!?']", " ", text)
    # Normalize whitespace again
    text = " ".join(text.split())
    return text.strip()


def truncate_text(text: str, max_length: int = 8000) -> str:
    """Truncate text to maximum length for embedding API limits.

    Args:
        text: Text to truncate
        max_length: Maximum character length

    Returns:
        Truncated text
    """
    if len(text) <= max_length:
        return text
    return text[:max_length].rsplit(" ", 1)[0]


def hash_text(text: str) -> str:
    """Generate SHA256 hash of text for change detection.

    Args:
        text: Text to hash

    Returns:
        Hex digest of SHA256 hash
    """
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build_product_search_text(product: "Product", include_variants: bool = True) -> str:
    """Build comprehensive search text for a product.

    Combines product name, description, category, attributes, and variant
    information into a single text block optimized for embedding generation.

    Args:
        product: Product instance to build text for
        include_variants: Whether to include variant information

    Returns:
        Combined text for embedding
    """
    parts = []

    # Product name (weighted by repetition for importance)
    if product.name:
        parts.append(f"Product: {product.name}")
        parts.append(product.name)  # Repeat for emphasis

    # Category hierarchy
    if product.category:
        category_path = _get_category_path(product.category)
        if category_path:
            parts.append(f"Category: {category_path}")

    # Description
    if product.description_plaintext:
        parts.append(f"Description: {clean_text(product.description_plaintext)}")

    # Product attributes
    attribute_text = _get_product_attributes_text(product)
    if attribute_text:
        parts.append(f"Attributes: {attribute_text}")

    # Variant information
    if include_variants:
        variant_text = _get_variants_text(product)
        if variant_text:
            parts.append(f"Variants: {variant_text}")

    combined = " | ".join(parts)
    return truncate_text(clean_text(combined))


def _get_category_path(category) -> str:
    """Get full category path from leaf to root.

    Args:
        category: Category instance

    Returns:
        Category path string (e.g., "Electronics > Audio > Headphones")
    """
    path_parts = []
    current = category

    while current:
        path_parts.append(current.name)
        current = current.parent

    return " > ".join(reversed(path_parts))


def _get_product_attributes_text(product: "Product") -> str:
    """Extract attribute values as text.

    Args:
        product: Product instance

    Returns:
        Comma-separated attribute values
    """
    try:
        # Get assigned attribute values
        attribute_values = []
        for assignment in product.attributevalues.all():
            value = assignment.value
            if value and value.name:
                attr_name = value.attribute.name if value.attribute else ""
                attribute_values.append(f"{attr_name}: {value.name}")
        return ", ".join(attribute_values)
    except Exception:
        return ""


def _get_variants_text(product: "Product") -> str:
    """Extract variant information as text.

    Args:
        product: Product instance

    Returns:
        Comma-separated variant descriptions
    """
    try:
        variant_parts = []
        for variant in product.variants.all()[:10]:  # Limit to prevent huge texts
            if variant.name:
                variant_parts.append(variant.name)
            if variant.sku:
                variant_parts.append(f"SKU: {variant.sku}")
        return ", ".join(variant_parts)
    except Exception:
        return ""
