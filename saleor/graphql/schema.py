"""Main GraphQL schema for AI Search POC."""

import graphene
from graphene import relay

from saleor.graphql.ai_search.schema import AISearchMutations, AISearchQueries
from saleor.graphql.product.types import ProductType, ProductCountableConnection
from saleor.graphql.account.types import UserType
from saleor.product.models import Product
from saleor.account.models import User
from saleor.channel.models import Channel


class ChannelType(graphene.ObjectType):
    """GraphQL type for Channel."""

    class Meta:
        interfaces = (relay.Node,)

    name = graphene.String()
    slug = graphene.String()
    currency_code = graphene.String()
    is_active = graphene.Boolean()


class Query(AISearchQueries, graphene.ObjectType):
    """Root query type."""

    # Node interface
    node = relay.Node.Field()

    # Product queries
    product = graphene.Field(
        ProductType,
        id=graphene.ID(description="Product ID."),
        slug=graphene.String(description="Product slug."),
        channel=graphene.String(description="Channel slug."),
    )
    products = graphene.Field(
        ProductCountableConnection,
        channel=graphene.String(required=True),
        first=graphene.Int(default_value=20),
    )

    # User queries
    me = graphene.Field(UserType, description="Current authenticated user.")

    # Channel queries
    channel = graphene.Field(
        ChannelType,
        slug=graphene.String(description="Channel slug."),
    )
    channels = graphene.List(ChannelType, description="List of all channels.")

    @staticmethod
    def resolve_product(root, info, id=None, slug=None, channel=None):
        """Resolve a single product."""
        if id:
            try:
                return Product.objects.get(pk=id)
            except Product.DoesNotExist:
                return None
        if slug:
            try:
                return Product.objects.get(slug=slug)
            except Product.DoesNotExist:
                return None
        return None

    @staticmethod
    def resolve_products(root, info, channel, first=20):
        """Resolve products list."""
        products = list(Product.objects.all()[:first])
        total_count = Product.objects.count()
        
        # Create Edge objects
        edges = [
            type('ProductEdge', (), {
                'node': product,
                'cursor': str(i),
            })()
            for i, product in enumerate(products)
        ]
        
        # Create PageInfo
        page_info = type('PageInfo', (), {
            'has_next_page': total_count > first,
            'has_previous_page': False,
            'start_cursor': edges[0].cursor if edges else None,
            'end_cursor': edges[-1].cursor if edges else None,
        })()
        
        # Create Connection object with length for total_count resolver
        connection = type('ProductCountableConnection', (), {
            'edges': edges,
            'page_info': page_info,
            'total_count': total_count,
            'length': total_count,  # Used by CountableConnection.resolve_total_count
            'iterable': products,
        })()
        
        return connection

    @staticmethod
    def resolve_me(root, info):
        """Resolve current user."""
        user = info.context.user
        if user.is_authenticated:
            return user
        return None

    @staticmethod
    def resolve_channel(root, info, slug=None):
        """Resolve a channel by slug."""
        if slug:
            try:
                return Channel.objects.get(slug=slug)
            except Channel.DoesNotExist:
                return None
        return Channel.get_default_channel()

    @staticmethod
    def resolve_channels(root, info):
        """Resolve all channels."""
        return Channel.objects.filter(is_active=True)


class Mutation(AISearchMutations, graphene.ObjectType):
    """Root mutation type."""

    pass


schema = graphene.Schema(query=Query, mutation=Mutation)
