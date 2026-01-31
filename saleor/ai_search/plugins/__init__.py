"""AI Search plugin system.

Provides abstract base class and concrete implementations for
different AI providers (Azure OpenAI, OpenAI).
"""

from .base import AISearchPlugin, AISearchPluginConfig
from .azure_openai import AzureOpenAISearchPlugin
from .openai import OpenAISearchPlugin

__all__ = [
    "AISearchPlugin",
    "AISearchPluginConfig",
    "AzureOpenAISearchPlugin",
    "OpenAISearchPlugin",
]
