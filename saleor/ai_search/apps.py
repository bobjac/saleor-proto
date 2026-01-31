"""Django app configuration for AI Search."""

from django.apps import AppConfig


class AISearchConfig(AppConfig):
    """Configuration for the AI Search application."""

    name = "saleor.ai_search"
    verbose_name = "AI-Powered Search & Recommendations"
    default_auto_field = "django.db.models.AutoField"

    def ready(self):
        """Initialize app when Django starts."""
        # Import signals to register handlers
        from . import signals  # noqa: F401
