"""Stub Product filters for AI Search POC."""

import graphene


class ProductFilterInput(graphene.InputObjectType):
    """Input type for filtering products."""

    search = graphene.String(description="Search products by name or description.")
    categories = graphene.List(
        graphene.ID,
        description="Filter by category IDs.",
    )
    product_types = graphene.List(
        graphene.ID,
        description="Filter by product type IDs.",
    )
    price_range = graphene.Field(
        "saleor.graphql.product.filters.PriceRangeInput",
        description="Filter by price range.",
    )
    is_published = graphene.Boolean(description="Filter by published status.")


class PriceRangeInput(graphene.InputObjectType):
    """Input type for price range filtering."""

    gte = graphene.Float(description="Minimum price.")
    lte = graphene.Float(description="Maximum price.")
