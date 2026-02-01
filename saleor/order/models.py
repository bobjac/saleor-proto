"""Stub Order model for AI Search POC.

This is a minimal stub that provides just enough for signals registration.
In the real Saleor, this is a full Order model with payment, shipping, etc.
"""

from django.conf import settings
from django.db import models


class Order(models.Model):
    """Stub Order model for AI Search signal registration."""

    class Meta:
        app_label = "order"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
    )
    status = models.CharField(max_length=32, default="draft")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Order {self.id}"
