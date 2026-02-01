#!/usr/bin/env python
"""Fix channel listings for products."""
import os
import sys

# Add project to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "saleor.settings")

import django
django.setup()

from saleor.product.models import Product, ProductChannelListing
from saleor.channel.models import Channel

print("Products:", Product.objects.count())
print("Channels:", list(Channel.objects.values_list("slug", flat=True)))
print("Channel Listings:", ProductChannelListing.objects.count())

# Get default channel
channel = Channel.objects.filter(slug="default-channel").first()
if channel:
    print(f"Default channel: {channel}")
    # Add channel listings for all products
    for product in Product.objects.all():
        listing, created = ProductChannelListing.objects.get_or_create(
            product=product,
            channel=channel,
            defaults={"is_published": True}
        )
        if created:
            print(f"Created listing for {product.name}")
        else:
            print(f"Listing exists for {product.name}")
            
print("Channel Listings after:", ProductChannelListing.objects.count())
