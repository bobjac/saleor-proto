"""Stub Product GraphQL types for AI Search POC."""

import graphene
from graphene import relay
from graphene_django import DjangoObjectType

from saleor.product.models import Category, Product, ProductType, ProductVariant
from saleor.graphql.core.types import CountableConnection


class CategoryType(DjangoObjectType):
    """GraphQL type for Category."""

    class Meta:
        model = Category
        interfaces = (relay.Node,)
        fields = ["id", "name", "slug", "description"]


class ProductTypeType(DjangoObjectType):
    """GraphQL type for ProductType."""

    class Meta:
        model = ProductType
        interfaces = (relay.Node,)
        fields = ["id", "name", "slug", "has_variants"]


class ProductType(DjangoObjectType):
    """GraphQL type for Product."""

    class Meta:
        model = Product
        interfaces = (relay.Node,)
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "description_plaintext",
            "category",
            "product_type",
            "created_at",
            "updated_at",
        ]

    category = graphene.Field(CategoryType)
    product_type = graphene.Field(ProductTypeType)


class ProductCountableConnection(CountableConnection):
    """Connection for paginated Product results."""

    class Meta:
        node = ProductType


class ProductVariantType(DjangoObjectType):
    """GraphQL type for ProductVariant."""

    class Meta:
        model = ProductVariant
        interfaces = (relay.Node,)
        fields = ["id", "sku", "name", "product"]
