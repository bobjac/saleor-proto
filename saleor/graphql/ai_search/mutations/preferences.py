"""GraphQL mutations for search preferences."""

import graphene
from graphene import relay

from saleor.graphql.ai_search.types.preferences import (
    SearchPreferencesInput,
    UserSearchPreference,
)


class AccountUpdateSearchPreferencesResult(graphene.ObjectType):
    """Result of updating search preferences."""

    search_preferences = graphene.Field(
        UserSearchPreference,
        description="Updated search preferences.",
    )
    errors = graphene.List(
        graphene.NonNull("saleor.graphql.account.types.AccountError"),
        required=True,
        description="List of errors.",
    )


class AccountResetSearchPreferencesResult(graphene.ObjectType):
    """Result of resetting search preferences."""

    success = graphene.Boolean(
        required=True,
        description="Whether the reset was successful.",
    )
    errors = graphene.List(
        graphene.NonNull("saleor.graphql.account.types.AccountError"),
        required=True,
        description="List of errors.",
    )


class AccountUpdateSearchPreferences(graphene.Mutation):
    """Update user's search preferences for personalization."""

    class Arguments:
        input = SearchPreferencesInput(
            required=True,
            description="Search preferences to update.",
        )

    class Meta:
        description = "Update user's search preferences."

    Output = AccountUpdateSearchPreferencesResult

    @classmethod
    def mutate(cls, root, info, input):
        """Execute the mutation."""
        from saleor.ai_search.models import UserSearchPreference

        user = info.context.user
        if not user or not user.is_authenticated:
            return AccountUpdateSearchPreferencesResult(
                search_preferences=None,
                errors=[{
                    "field": None,
                    "message": "Authentication required.",
                    "code": "REQUIRED",
                }],
            )

        # Get or create preferences
        preference, created = UserSearchPreference.objects.get_or_create(
            user=user,
            defaults={
                "personalization_enabled": True,
                "preferred_categories": [],
                "price_range": {},
                "size_preferences": {},
            },
        )

        # Update fields
        if input.personalization_enabled is not None:
            preference.personalization_enabled = input.personalization_enabled

        if input.preferred_categories is not None:
            # Convert global IDs to database IDs
            from graphene import Node
            category_ids = []
            for global_id in input.preferred_categories:
                try:
                    _, db_id = Node.from_global_id(global_id)
                    category_ids.append(int(db_id))
                except Exception:
                    pass
            preference.preferred_categories = category_ids

        if input.price_range is not None:
            preference.price_range = {
                "min": input.price_range.min,
                "max": input.price_range.max,
            }

        if input.size_preferences is not None:
            preference.size_preferences = input.size_preferences

        preference.save()

        return AccountUpdateSearchPreferencesResult(
            search_preferences=preference,
            errors=[],
        )


class AccountResetSearchPreferences(graphene.Mutation):
    """Reset user's search preferences to defaults."""

    class Meta:
        description = "Reset user's search preferences."

    Output = AccountResetSearchPreferencesResult

    @classmethod
    def mutate(cls, root, info):
        """Execute the mutation."""
        from saleor.ai_search.models import UserSearchPreference

        user = info.context.user
        if not user or not user.is_authenticated:
            return AccountResetSearchPreferencesResult(
                success=False,
                errors=[{
                    "field": None,
                    "message": "Authentication required.",
                    "code": "REQUIRED",
                }],
            )

        # Delete preferences to reset to defaults
        UserSearchPreference.objects.filter(user=user).delete()

        return AccountResetSearchPreferencesResult(
            success=True,
            errors=[],
        )
