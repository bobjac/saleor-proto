#!/usr/bin/env python
"""Seed script to populate the database with sample data for testing."""

import os
import sys
import django

# Setup Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "saleor.settings")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
django.setup()

from decimal import Decimal
from saleor.product.models import Category, ProductType, Product
from saleor.channel.models import Channel
from saleor.account.models import User


def create_channels():
    """Create sample channels."""
    print("Creating channels...")
    
    channels = [
        {"name": "Default Channel", "slug": "default-channel", "currency_code": "USD"},
        {"name": "UK Store", "slug": "uk-store", "currency_code": "GBP"},
        {"name": "EU Store", "slug": "eu-store", "currency_code": "EUR"},
    ]
    
    for channel_data in channels:
        channel, created = Channel.objects.get_or_create(
            slug=channel_data["slug"],
            defaults=channel_data,
        )
        if created:
            print(f"  Created channel: {channel.name}")
        else:
            print(f"  Channel exists: {channel.name}")
    
    return Channel.objects.get(slug="default-channel")


def create_categories():
    """Create sample categories."""
    print("Creating categories...")
    
    categories = [
        {"name": "Clothing", "slug": "clothing"},
        {"name": "Electronics", "slug": "electronics"},
        {"name": "Home & Garden", "slug": "home-garden"},
        {"name": "Sports & Outdoors", "slug": "sports-outdoors"},
    ]
    
    subcategories = {
        "clothing": [
            {"name": "T-Shirts", "slug": "t-shirts"},
            {"name": "Dresses", "slug": "dresses"},
            {"name": "Jeans", "slug": "jeans"},
            {"name": "Jackets", "slug": "jackets"},
        ],
        "electronics": [
            {"name": "Phones", "slug": "phones"},
            {"name": "Laptops", "slug": "laptops"},
            {"name": "Headphones", "slug": "headphones"},
        ],
        "sports-outdoors": [
            {"name": "Running", "slug": "running"},
            {"name": "Yoga", "slug": "yoga"},
            {"name": "Camping", "slug": "camping"},
        ],
    }
    
    for cat_data in categories:
        category, created = Category.objects.get_or_create(
            slug=cat_data["slug"],
            defaults=cat_data,
        )
        if created:
            print(f"  Created category: {category.name}")
        
        # Create subcategories
        for subcat_data in subcategories.get(cat_data["slug"], []):
            subcat, created = Category.objects.get_or_create(
                slug=subcat_data["slug"],
                defaults={**subcat_data, "parent": category},
            )
            if created:
                print(f"    Created subcategory: {subcat.name}")


def create_product_types():
    """Create sample product types."""
    print("Creating product types...")
    
    product_types = [
        {"name": "Apparel", "slug": "apparel", "has_variants": True},
        {"name": "Electronics", "slug": "electronics", "has_variants": True},
        {"name": "Simple Product", "slug": "simple", "has_variants": False},
    ]
    
    for pt_data in product_types:
        pt, created = ProductType.objects.get_or_create(
            slug=pt_data["slug"],
            defaults=pt_data,
        )
        if created:
            print(f"  Created product type: {pt.name}")


def create_products():
    """Create sample products for AI search testing."""
    print("Creating products...")
    
    apparel_type = ProductType.objects.get(slug="apparel")
    electronics_type = ProductType.objects.get(slug="electronics")
    
    products = [
        # Clothing
        {
            "name": "Classic Red Cotton T-Shirt",
            "slug": "classic-red-cotton-tshirt",
            "description": "A comfortable, breathable cotton t-shirt in vibrant red. Perfect for casual everyday wear.",
            "description_plaintext": "A comfortable, breathable cotton t-shirt in vibrant red. Perfect for casual everyday wear. Made from 100% organic cotton. Machine washable.",
            "product_type": apparel_type,
            "category": Category.objects.get(slug="t-shirts"),
        },
        {
            "name": "Slim Fit Blue Jeans",
            "slug": "slim-fit-blue-jeans",
            "description": "Modern slim fit jeans in classic blue denim. Stretchy comfort fabric for all-day wear.",
            "description_plaintext": "Modern slim fit jeans in classic blue denim. Stretchy comfort fabric for all-day wear. 98% cotton, 2% elastane.",
            "product_type": apparel_type,
            "category": Category.objects.get(slug="jeans"),
        },
        {
            "name": "Elegant Black Evening Dress",
            "slug": "elegant-black-evening-dress",
            "description": "Sophisticated black dress perfect for formal occasions. Features a flattering A-line silhouette.",
            "description_plaintext": "Sophisticated black dress perfect for formal occasions. Features a flattering A-line silhouette. Knee length with subtle lace details.",
            "product_type": apparel_type,
            "category": Category.objects.get(slug="dresses"),
        },
        {
            "name": "Lightweight Running Jacket",
            "slug": "lightweight-running-jacket",
            "description": "Water-resistant running jacket with reflective details for visibility. Breathable and packable.",
            "description_plaintext": "Water-resistant running jacket with reflective details for visibility. Breathable and packable. Perfect for early morning jogs.",
            "product_type": apparel_type,
            "category": Category.objects.get(slug="jackets"),
        },
        {
            "name": "Cozy Winter Fleece Hoodie",
            "slug": "cozy-winter-fleece-hoodie",
            "description": "Ultra-soft fleece hoodie for cold weather. Features kangaroo pocket and adjustable drawstring hood.",
            "description_plaintext": "Ultra-soft fleece hoodie for cold weather. Features kangaroo pocket and adjustable drawstring hood. Available in multiple colors.",
            "product_type": apparel_type,
            "category": Category.objects.get(slug="jackets"),
        },
        # Electronics
        {
            "name": "Wireless Noise-Canceling Headphones",
            "slug": "wireless-noise-canceling-headphones",
            "description": "Premium over-ear headphones with active noise cancellation. 30-hour battery life.",
            "description_plaintext": "Premium over-ear headphones with active noise cancellation. 30-hour battery life. Bluetooth 5.0 connectivity. Rich, balanced sound.",
            "product_type": electronics_type,
            "category": Category.objects.get(slug="headphones"),
        },
        {
            "name": "Ultra-Thin Laptop 14-inch",
            "slug": "ultra-thin-laptop-14",
            "description": "Powerful and portable laptop with 14-inch display. Perfect for professionals on the go.",
            "description_plaintext": "Powerful and portable laptop with 14-inch display. Perfect for professionals on the go. Intel Core i7, 16GB RAM, 512GB SSD.",
            "product_type": electronics_type,
            "category": Category.objects.get(slug="laptops"),
        },
        {
            "name": "Smart Fitness Watch",
            "slug": "smart-fitness-watch",
            "description": "Track your workouts, sleep, and heart rate. Water-resistant with GPS and 7-day battery.",
            "description_plaintext": "Track your workouts, sleep, and heart rate. Water-resistant with GPS and 7-day battery. Compatible with iOS and Android.",
            "product_type": electronics_type,
            "category": Category.objects.get(slug="electronics"),
        },
        # Sports
        {
            "name": "Professional Running Shoes",
            "slug": "professional-running-shoes",
            "description": "High-performance running shoes with responsive cushioning. Designed for marathon training.",
            "description_plaintext": "High-performance running shoes with responsive cushioning. Designed for marathon training. Lightweight mesh upper for breathability.",
            "product_type": apparel_type,
            "category": Category.objects.get(slug="running"),
        },
        {
            "name": "Premium Yoga Mat",
            "slug": "premium-yoga-mat",
            "description": "Extra-thick yoga mat with superior grip. Non-slip surface for all yoga styles.",
            "description_plaintext": "Extra-thick yoga mat with superior grip. Non-slip surface for all yoga styles. Eco-friendly materials. Includes carrying strap.",
            "product_type": ProductType.objects.get(slug="simple"),
            "category": Category.objects.get(slug="yoga"),
        },
    ]
    
    for product_data in products:
        product, created = Product.objects.get_or_create(
            slug=product_data["slug"],
            defaults=product_data,
        )
        if created:
            print(f"  Created product: {product.name}")
        else:
            print(f"  Product exists: {product.name}")


def create_users():
    """Create sample users."""
    print("Creating users...")
    
    # Admin user
    admin, created = User.objects.get_or_create(
        email="admin@example.com",
        defaults={
            "username": "admin",
            "is_staff": True,
            "is_superuser": True,
        },
    )
    if created:
        admin.set_password("admin123")
        admin.save()
        print("  Created admin user: admin@example.com (password: admin123)")
    
    # Regular user
    user, created = User.objects.get_or_create(
        email="user@example.com",
        defaults={
            "username": "testuser",
            "first_name": "Test",
            "last_name": "User",
        },
    )
    if created:
        user.set_password("user123")
        user.save()
        print("  Created test user: user@example.com (password: user123)")


def main():
    """Run all seed functions."""
    print("\n=== Seeding AI Search POC Database ===\n")
    
    create_channels()
    create_categories()
    create_product_types()
    create_products()
    create_users()
    
    print("\n=== Seeding Complete ===")
    print(f"\nSummary:")
    print(f"  Channels: {Channel.objects.count()}")
    print(f"  Categories: {Category.objects.count()}")
    print(f"  Product Types: {ProductType.objects.count()}")
    print(f"  Products: {Product.objects.count()}")
    print(f"  Users: {User.objects.count()}")
    print(f"\nYou can now:")
    print(f"  - Access GraphQL at http://localhost:8000/graphql/")
    print(f"  - Login as admin@example.com / admin123")


if __name__ == "__main__":
    main()
