"""docfill: fill {{placeholder}} document templates from JSON or CSV data."""

from .core import DocfillError, check_fields, fill, find_placeholders

__version__ = "0.1.0"
__all__ = ["DocfillError", "check_fields", "fill", "find_placeholders", "__version__"]
