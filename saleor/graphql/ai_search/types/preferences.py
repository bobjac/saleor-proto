"""GraphQL types for user search preferences."""

import graphene


class PriceRange(graphene.ObjectType):
    """Price range preferences."""

    min = graphene.Float(description="Minimum price.")
    max = graphene.Float(description="Maximum price.")


class UserSearchPreference(graphene.ObjectType):
    """User's search preference settings."""

    personalization_enabled = graphene.Boolean(
        required=True,
        description="Whether personalization is enabled.",
    )
    preferred_categories = graphene.List(
        "saleor.graphql.product.types.CategoryType",
        required=True,
        description="User's preferred categories.",
    )
    price_range = graphene.Field(
        PriceRange,
        description="Price range preferences.",
    )
    updated_at = graphene.DateTime(
        required=True,
        description="Last update timestamp.",
    )

    @staticmethod
    def resolve_preferred_categories(root, info):
        """Resolve preferred categories from IDs."""
        from saleor.product.models import Category

        if not root.preferred_categories:
            return []

        return Category.objects.filter(id__in=root.preferred_categories)

    @staticmethod
    def resolve_price_range(root, info):
        """Resolve price range."""
        if not root.price_range:
            return None

        return PriceRange(
            min=root.price_range.get("min"),
            max=root.price_range.get("max"),
        )


class PriceRangeInput(graphene.InputObjectType):
    """Input for price range preferences."""

    min = graphene.Float(description="Minimum price.")
    max = graphene.Float(description="Maximum price.")


class SearchPreferencesInput(graphene.InputObjectType):
    """Input for updating search preferences."""

    personalization_enabled = graphene.Boolean(
        description="Enable/disable personalization."
    )
    preferred_categories = graphene.List(
        graphene.ID,
        description="Preferred category IDs.",
    )
    price_range = graphene.Field(
        PriceRangeInput,
        description="Price range preferences.",
    )
    size_preferences = graphene.JSONString(
        description="Size preferences by category."
    )
