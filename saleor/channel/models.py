"""Stub Channel model for AI Search POC."""

from django.db import models


class Channel(models.Model):
    """Stub Channel model for AI Search POC.
    
    Channels represent different storefronts/markets with their own
    currencies, languages, and product availability.
    """

    name = models.CharField(max_length=250)
    slug = models.SlugField(max_length=255, unique=True)
    currency_code = models.CharField(max_length=3, default="USD")
    is_active = models.BooleanField(default=True)
    
    # Default country for the channel
    default_country = models.CharField(max_length=2, default="US")

    class Meta:
        app_label = "channel"
        ordering = ("slug",)

    def __str__(self):
        return self.name

    @classmethod
    def get_default_channel(cls):
        """Get or create the default channel."""
        channel, _ = cls.objects.get_or_create(
            slug="default-channel",
            defaults={
                "name": "Default Channel",
                "currency_code": "USD",
                "is_active": True,
            },
        )
        return channel
