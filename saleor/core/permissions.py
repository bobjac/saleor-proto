"""Stub permissions for AI Search POC."""

from enum import Enum


class BasePermissionEnum(Enum):
    """Base class for permission enums."""

    @property
    def codename(self):
        return self.value.split(".")[1] if "." in self.value else self.value


class ProductPermissions(BasePermissionEnum):
    """Product-related permissions."""

    MANAGE_PRODUCTS = "product.manage_products"


class AccountPermissions(BasePermissionEnum):
    """Account-related permissions."""

    MANAGE_USERS = "account.manage_users"
    MANAGE_STAFF = "account.manage_staff"


class AuthorizationFilters(BasePermissionEnum):
    """Authorization filters for queries."""

    AUTHENTICATED_USER = "authorization.authenticated_user"
    AUTHENTICATED_STAFF_USER = "authorization.authenticated_staff_user"


def permission_required(perms):
    """Decorator stub for permission checking."""
    def decorator(func):
        func._permissions = perms
        return func
    return decorator
