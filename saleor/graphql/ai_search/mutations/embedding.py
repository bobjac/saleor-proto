"""GraphQL mutations for embedding management."""

import graphene
from graphene import relay

from saleor.graphql.ai_search.enums import AISearchErrorCode
from saleor.graphql.ai_search.types.search import AISearchError


class ProductRegenerateEmbeddingResult(graphene.ObjectType):
    """Result of regenerating product embedding."""

    product = graphene.Field(
        "saleor.graphql.product.types.ProductType",
        description="The product.",
    )
    job_id = graphene.String(
        description="Job ID for tracking embedding generation.",
    )
    errors = graphene.List(
        graphene.NonNull(AISearchError),
        required=True,
        description="List of errors.",
    )


class ProductRegenerateEmbedding(graphene.Mutation):
    """Force regenerate embedding for a product (admin only)."""

    class Arguments:
        id = graphene.ID(
            required=True,
            description="Product ID.",
        )

    class Meta:
        description = "Force regenerate embedding for a product."

    Output = ProductRegenerateEmbeddingResult

    @classmethod
    def mutate(cls, root, info, id):
        """Execute the mutation."""
        from graphene import Node
        from saleor.product.models import Product
        from saleor.ai_search.tasks import generate_product_embedding_task

        # Check permissions
        user = info.context.user
        if not user or not user.is_authenticated or not user.is_staff:
            return ProductRegenerateEmbeddingResult(
                product=None,
                job_id=None,
                errors=[AISearchError(
                    field=None,
                    message="Permission denied. Staff access required.",
                    code=AISearchErrorCode.AI_SERVICE_UNAVAILABLE,
                )],
            )

        # Parse product ID
        try:
            _, product_id = Node.from_global_id(id)
            product_id = int(product_id)
        except Exception:
            return ProductRegenerateEmbeddingResult(
                product=None,
                job_id=None,
                errors=[AISearchError(
                    field="id",
                    message="Invalid product ID.",
                    code=AISearchErrorCode.PRODUCT_NOT_FOUND,
                )],
            )

        # Get product
        try:
            product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return ProductRegenerateEmbeddingResult(
                product=None,
                job_id=None,
                errors=[AISearchError(
                    field="id",
                    message="Product not found.",
                    code=AISearchErrorCode.PRODUCT_NOT_FOUND,
                )],
            )

        # Queue embedding regeneration
        try:
            task = generate_product_embedding_task.delay(product_id)
            job_id = task.id
        except Exception as e:
            return ProductRegenerateEmbeddingResult(
                product=product,
                job_id=None,
                errors=[AISearchError(
                    field=None,
                    message=f"Failed to queue embedding task: {str(e)}",
                    code=AISearchErrorCode.AI_SERVICE_UNAVAILABLE,
                )],
            )

        return ProductRegenerateEmbeddingResult(
            product=product,
            job_id=job_id,
            errors=[],
        )
