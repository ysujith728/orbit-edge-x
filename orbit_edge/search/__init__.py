"""CORE-15 search that sends the question to the data."""

from .federated import SearchResult, ask
from .index import SightingIndex
from .models import SearchQuery, Sighting
from .phrase import parse_phrase

__all__ = [
    "SearchQuery",
    "SearchResult",
    "Sighting",
    "SightingIndex",
    "ask",
    "parse_phrase",
]
