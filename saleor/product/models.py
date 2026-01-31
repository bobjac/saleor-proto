"""Stub Product models for AI Search POC.

These are minimal implementations to allow the AI search module to function
without the full Saleor codebase.
"""

from django.db import models
from django.utils.text import slugify


class Category(models.Model):
    """Stub Category model."""

    name = models.CharField(max_length=250)
    slug = models.SlugField(max_length=255, unique=True)
    description = models.TextField(blank=True)
    parent = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        related_name="children",
        on_delete=models.CASCADE,
    )

    class Meta:
        app_label = "product"
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class ProductType(models.Model):
    """Stub ProductType model."""

    name = models.CharField(max_length=250)
    slug = models.SlugField(max_length=255, unique=True)
    has_variants = models.BooleanField(default=True)
    is_shipping_required = models.BooleanField(default=True)
    is_digital = models.BooleanField(default=False)

    class Meta:
        app_label = "product"

    def __str__(self):
        return self.name


class Product(models.Model):
    """Stub Product model for AI Search POC.
    
    Contains the essential fields needed for AI search functionality.
    """

    name = models.CharField(max_length=250)
    slug = models.SlugField(max_length=255, unique=True)
    description = models.TextField(blank=True)
    description_plaintext = models.TextField(blank=True)
    
    product_type = models.ForeignKey(
        ProductType,
        related_name="products",
        on_delete=models.CASCADE,
    )
    category = models.ForeignKey(
        Category,
        related_name="products",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # For search
    search_document = models.TextField(blank=True, default="")
    search_vector = models.TextField(blank=True)  # Simplified - real Saleor uses SearchVectorField
    
    # Metadata
    metadata = models.JSONField(blank=True, default=dict)
    private_metadata = models.JSONField(blank=True, default=dict)

    class Meta:
        app_label = "product"
        ordering = ("slug",)

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        # Update search document
        self.search_document = f"{self.name} {self.description_plaintext}"
        super().save(*args, **kwargs)

    def get_search_text(self) -> str:
        """Get text representation for embedding generation."""
        parts = [self.name]
        if self.description_plaintext:
            parts.append(self.description_plaintext)
        if self.category:
            parts.append(self.category.name)
        return " ".join(parts)


class ProductVariant(models.Model):
    """Stub ProductVariant model."""

    sku = models.CharField(max_length=255, unique=True, null=True, blank=True)
    name = models.CharField(max_length=255, blank=True)
    product = models.ForeignKey(
        Product,
        related_name="variants",
        on_delete=models.CASCADE,
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    metadata = models.JSONField(blank=True, default=dict)

    class Meta:
        app_label = "product"

    def __str__(self):
        return self.name or self.sku or str(self.pk)


class ProductChannelListing(models.Model):
    """Stub ProductChannelListing for channel-specific product data."""

    product = models.ForeignKey(
        Product,
        related_name="channel_listings",
        on_delete=models.CASCADE,
    )
    channel = models.ForeignKey(
        "channel.Channel",
        related_name="product_listings",
        on_delete=models.CASCADE,
    )
    is_published = models.BooleanField(default=False)
    published_at = models.DateTimeField(null=True, blank=True)
    visible_in_listings = models.BooleanField(default=True)

    class Meta:
        app_label = "product"
        unique_together = [["product", "channel"]]

    def __str__(self):
        return f"{self.product} in {self.channel}"
