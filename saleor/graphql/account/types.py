"""Stub User GraphQL types for AI Search POC."""

import graphene
from graphene import relay
from graphene_django import DjangoObjectType

from saleor.account.models import User


class AccountErrorCode(graphene.Enum):
    """Account error codes."""

    GRAPHQL_ERROR = "graphql_error"
    INVALID = "invalid"
    NOT_FOUND = "not_found"
    REQUIRED = "required"
    UNIQUE = "unique"
    JWT_SIGNATURE_EXPIRED = "jwt_signature_expired"
    JWT_INVALID_TOKEN = "jwt_invalid_token"
    JWT_DECODE_ERROR = "jwt_decode_error"
    JWT_MISSING_TOKEN = "jwt_missing_token"
    JWT_INVALID_CSRF_TOKEN = "jwt_invalid_csrf_token"
    CHANNEL_INACTIVE = "channel_inactive"
    MISSING_CHANNEL_SLUG = "missing_channel_slug"
    ACCOUNT_NOT_CONFIRMED = "account_not_confirmed"


class AccountError(graphene.ObjectType):
    """Error type for account operations."""

    field = graphene.String(description="Name of a field that caused the error.")
    message = graphene.String(description="The error message.")
    code = graphene.Field(
        AccountErrorCode,
        description="The error code.",
        required=True,
    )


class UserType(DjangoObjectType):
    """GraphQL type for User."""

    class Meta:
        model = User
        interfaces = (relay.Node,)
        fields = ["id", "email", "first_name", "last_name", "is_staff", "is_active"]
