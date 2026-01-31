"""Stub GraphQL mutations for AI Search POC."""

import graphene
from graphene import ObjectType


class Error(graphene.ObjectType):
    """Standard error type for mutations."""

    field = graphene.String(description="Name of a field that caused the error.")
    message = graphene.String(description="The error message.")
    code = graphene.String(description="The error code.")


class BaseMutation(graphene.Mutation):
    """Base mutation class following Saleor patterns."""

    class Meta:
        abstract = True

    errors = graphene.List(
        graphene.NonNull(Error),
        default_value=[],
        description="List of errors that occurred executing the mutation.",
    )

    @classmethod
    def mutate(cls, root, info, **kwargs):
        """Override in subclasses."""
        raise NotImplementedError

    @classmethod
    def get_node_or_error(cls, info, node_id, *, field="id", only_type=None):
        """Get a node by ID or return error."""
        try:
            node = graphene.Node.get_node_from_global_id(info, node_id, only_type)
            if node is None:
                raise Exception(f"Could not resolve {field} with id {node_id}")
            return node
        except Exception as e:
            return None

    @classmethod
    def success_response(cls, instance=None, **kwargs):
        """Return a successful response."""
        return cls(errors=[], **kwargs)

    @classmethod
    def error_response(cls, field, message, code="INVALID"):
        """Return an error response."""
        return cls(errors=[Error(field=field, message=message, code=code)])


class ModelMutation(BaseMutation):
    """Base mutation for model operations."""

    class Meta:
        abstract = True

    @classmethod
    def get_instance(cls, info, **data):
        """Get model instance for mutation."""
        raise NotImplementedError

    @classmethod
    def perform_mutation(cls, root, info, **data):
        """Perform the mutation."""
        raise NotImplementedError
