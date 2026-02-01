"""GraphQL types for recommendations."""

import graphene
from graphene import relay


class FrequentlyBoughtTogetherEdge(graphene.ObjectType):
    """Edge for frequently bought together connection."""

    node = graphene.Field(
        "saleor.graphql.product.types.ProductType",
        required=True,
        description="The recommended product.",
    )
    cursor = graphene.String(required=True, description="Cursor for pagination.")
    co_occurrence_count = graphene.Int(
        required=True,
        description="Number of times bought together.",
    )
    confidence = graphene.Float(
        required=True,
        description="Confidence score (0.0-1.0).",
    )


class FrequentlyBoughtTogetherConnection(graphene.ObjectType):
    """Connection for frequently bought together products."""

    edges = graphene.List(
        graphene.NonNull(FrequentlyBoughtTogetherEdge),
        required=True,
        description="List of frequently bought together products.",
    )
    page_info = graphene.Field(
        "saleor.graphql.ai_search.types.search.PageInfo",
        required=True,
        description="Pagination information.",
    )


class Recommendation(graphene.ObjectType):
    """A personalized product recommendation."""

    product = graphene.Field(
        "saleor.graphql.product.types.ProductType",
        required=True,
        description="The recommended product.",
    )
    score = graphene.Float(
        required=True,
        description="Recommendation score (0.0-1.0).",
    )
    reason = graphene.String(
        required=True,
        description="Reason for the recommendation.",
    )


class SimilarProductEdge(graphene.ObjectType):
    """Edge for similar products connection."""

    node = graphene.Field(
        "saleor.graphql.product.types.ProductType",
        required=True,
        description="The similar product.",
    )
    cursor = graphene.String(required=True, description="Cursor for pagination.")
    similarity_score = graphene.Float(
        required=True,
        description="Similarity score (0.0-1.0).",
    )
