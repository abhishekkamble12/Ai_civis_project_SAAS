"""
Qdrant-backed vector memory interfaces.

Currently this module provides a thin abstraction that can be wired to the
real Qdrant instance and used by agents for long-term semantic recall.
"""

from __future__ import annotations

from typing import List, Optional


class QdrantMemory:
    """Stub interface for vector memory using Qdrant."""

    def __init__(self, url: str, api_key: Optional[str] = None) -> None:
        self._url = url
        self._api_key = api_key

    def search(self, collection: str, query_text: str, k: int = 5) -> List[str]:
        """Return a list of relevant memory snippets (placeholder implementation)."""
        # TODO: implement embedding + Qdrant search
        return []

    def add(self, collection: str, text: str) -> None:
        """Add a text snippet to the given collection (placeholder implementation)."""
        # TODO: implement embedding + Qdrant insert
        return None


