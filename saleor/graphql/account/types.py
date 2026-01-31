"""Stub User GraphQL types for AI Search POC."""

import graphene
from graphene import relay
from graphene_django import DjangoObjectType

from saleor.account.models import User


class UserType(DjangoObjectType):
    """GraphQL type for User."""

    class Meta:
        model = User
        interfaces = (relay.Node,)
        fields = ["id", "email", "first_name", "last_name", "is_staff", "is_active"]
