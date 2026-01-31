"""Stub GraphQL enums for AI Search POC."""

import graphene


def to_enum(enum_cls, type_name=None):
    """Convert a Python enum to a Graphene enum."""
    if type_name is None:
        type_name = enum_cls.__name__

    return graphene.Enum.from_enum(enum_cls, name=type_name)
