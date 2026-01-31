"""Stub GraphQL types for AI Search POC."""

import graphene
from graphene import ObjectType, relay
from graphene_django import DjangoObjectType


class ModelObjectType(DjangoObjectType):
    """Base object type for Django models."""

    class Meta:
        abstract = True

    @classmethod
    def get_node(cls, info, id):
        """Get node by ID."""
        try:
            return cls._meta.model.objects.get(pk=id)
        except cls._meta.model.DoesNotExist:
            return None


class CountableConnection(relay.Connection):
    """Connection with total count."""

    class Meta:
        abstract = True

    total_count = graphene.Int(description="Total number of items.")

    @staticmethod
    def resolve_total_count(root, info):
        """Resolve total count."""
        if hasattr(root, "length"):
            return root.length
        if hasattr(root, "iterable"):
            return len(root.iterable)
        return 0


class NonNullList(graphene.List):
    """A list type that doesn't accept null values."""

    def __init__(self, of_type, *args, **kwargs):
        super().__init__(graphene.NonNull(of_type), *args, **kwargs)
