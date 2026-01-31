"""Stub User model for AI Search POC."""

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Stub User model for AI Search POC.
    
    Extends Django's AbstractUser with fields needed for AI search.
    """

    email = models.EmailField(unique=True)
    
    # Metadata for personalization
    metadata = models.JSONField(blank=True, default=dict)
    private_metadata = models.JSONField(blank=True, default=dict)
    
    # For staff permissions
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    class Meta:
        app_label = "account"

    def __str__(self):
        return self.email

    def has_perm(self, perm, obj=None):
        """Check if user has a specific permission."""
        if self.is_superuser:
            return True
        return super().has_perm(perm, obj)

    def has_perms(self, perm_list, obj=None):
        """Check if user has all specified permissions."""
        if self.is_superuser:
            return True
        return all(self.has_perm(perm, obj) for perm in perm_list)
