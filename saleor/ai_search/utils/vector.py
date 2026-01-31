"""Vector operations for AI Search."""

import math
from collections.abc import Sequence


def normalize_vector(vector: Sequence[float]) -> list[float]:
    """Normalize a vector to unit length.

    Args:
        vector: Input vector

    Returns:
        Normalized vector with magnitude 1.0
    """
    magnitude = math.sqrt(sum(x * x for x in vector))
    if magnitude == 0:
        return list(vector)
    return [x / magnitude for x in vector]


def cosine_similarity(vec_a: Sequence[float], vec_b: Sequence[float]) -> float:
    """Calculate cosine similarity between two vectors.

    Args:
        vec_a: First vector
        vec_b: Second vector

    Returns:
        Cosine similarity score between -1 and 1

    Raises:
        ValueError: If vectors have different dimensions
    """
    if len(vec_a) != len(vec_b):
        raise ValueError(
            f"Vector dimension mismatch: {len(vec_a)} vs {len(vec_b)}"
        )

    dot_product = sum(a * b for a, b in zip(vec_a, vec_b))
    magnitude_a = math.sqrt(sum(a * a for a in vec_a))
    magnitude_b = math.sqrt(sum(b * b for b in vec_b))

    if magnitude_a == 0 or magnitude_b == 0:
        return 0.0

    return dot_product / (magnitude_a * magnitude_b)


def euclidean_distance(vec_a: Sequence[float], vec_b: Sequence[float]) -> float:
    """Calculate Euclidean distance between two vectors.

    Args:
        vec_a: First vector
        vec_b: Second vector

    Returns:
        Euclidean distance (0 = identical)

    Raises:
        ValueError: If vectors have different dimensions
    """
    if len(vec_a) != len(vec_b):
        raise ValueError(
            f"Vector dimension mismatch: {len(vec_a)} vs {len(vec_b)}"
        )

    return math.sqrt(sum((a - b) ** 2 for a, b in zip(vec_a, vec_b)))


def dot_product(vec_a: Sequence[float], vec_b: Sequence[float]) -> float:
    """Calculate dot product of two vectors.

    Args:
        vec_a: First vector
        vec_b: Second vector

    Returns:
        Dot product value

    Raises:
        ValueError: If vectors have different dimensions
    """
    if len(vec_a) != len(vec_b):
        raise ValueError(
            f"Vector dimension mismatch: {len(vec_a)} vs {len(vec_b)}"
        )

    return sum(a * b for a, b in zip(vec_a, vec_b))
