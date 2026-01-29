"""
Qdrant-backed vector memory interfaces.

Provides actual vector search using HuggingFace embeddings and the Qdrant vector database.
"""

from __future__ import annotations

from typing import List, Optional
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient
from qdrant_client.http import models


class QdrantMemory:
    """Interface for vector memory using Qdrant."""

    def __init__(self, url: str, api_key: Optional[str] = None) -> None:
        self._client = QdrantClient(url=url, api_key=api_key)
        self._embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

    def _get_vector_store(self, collection: str) -> QdrantVectorStore:
        """Helper to get a LangChain vector store instance."""
        return QdrantVectorStore(
            client=self._client,
            collection_name=collection,
            embeddings=self._embeddings,
        )

    async def search(self, collection: str, query_text: str, k: int = 5) -> List[str]:
        """Return a list of relevant memory snippets using semantic search."""
        vector_store = self._get_vector_store(collection)
        results = vector_store.similarity_search(query_text, k=k)
        return [res.page_content for res in results]

    async def add(self, collection: str, text: str, metadata: Optional[dict] = None) -> None:
        """Add a text snippet to the given collection."""
        vector_store = self._get_vector_store(collection)
        vector_store.add_texts(texts=[text], metadatas=[metadata] if metadata else None)

    async def initialize_collection(self, collection: str, vector_size: int = 384):
        """Initialize a collection if it doesn't exist."""
        if not self._client.collection_exists(collection_name=collection):
            self._client.create_collection(
                collection_name=collection,
                vectors_config=models.VectorParams(size=vector_size, distance=models.Distance.COSINE),
            )


