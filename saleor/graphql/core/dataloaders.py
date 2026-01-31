"""Stub DataLoader base for AI Search POC."""

from promise import Promise
from promise.dataloader import DataLoader as BaseDataLoader


class DataLoader(BaseDataLoader):
    """Base DataLoader with context support."""

    context_key = None

    def __init__(self, context=None):
        super().__init__()
        self.context = context

    @classmethod
    def get_instance(cls, context):
        """Get or create DataLoader instance for the context."""
        if not hasattr(context, "_dataloaders"):
            context._dataloaders = {}

        key = cls.context_key or cls.__name__
        if key not in context._dataloaders:
            context._dataloaders[key] = cls(context)

        return context._dataloaders[key]

    def batch_load_fn(self, keys):
        """Override in subclasses to load data."""
        raise NotImplementedError
