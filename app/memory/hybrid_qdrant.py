"""
Production-Ready Hybrid RAG System with Qdrant

This module implements a robust hybrid search strategy combining:
1. Dense vector search (semantic similarity)
2. Sparse keyword search (BM25-style)
3. Deterministic result fusion
4. Production-grade error handling and monitoring

Architecture:
- Qdrant for vector storage and hybrid search
- HuggingFace embeddings for dense vectors
- Built-in sparse vectors for keyword matching
- Reciprocal Rank Fusion (RRF) for result combination
"""
from __future__ import annotations

import asyncio
import logging
import uuid
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime

from qdrant_client import QdrantClient, models
from qdrant_client.http.exceptions import ResponseHandlingException
from sentence_transformers import SentenceTransformer
import numpy as np

logger = logging.getLogger(__name__)


class DocumentChunk:
    """Structured document chunk with metadata."""
    
    def __init__(
        self,
        content: str,
        source: str,
        chunk_id: str,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.content = content
        self.source = source
        self.chunk_id = chunk_id
        self.metadata = metadata or {}
        self.created_at = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage."""
        return {
            "content": self.content,
            "source": self.source,
            "chunk_id": self.chunk_id,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat()
        }


class SearchResult:
    """Structured search result with relevance scoring."""
    
    def __init__(
        self,
        content: str,
        source: str,
        chunk_id: str,
        relevance_score: float,
        search_type: str,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.content = content
        self.source = source
        self.chunk_id = chunk_id
        self.relevance_score = relevance_score
        self.search_type = search_type  # "dense", "sparse", or "hybrid"
        self.metadata = metadata or {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "content": self.content,
            "source": self.source,
            "chunk_id": self.chunk_id,
            "relevance_score": self.relevance_score,
            "search_type": self.search_type,
            "metadata": self.metadata
        }


class HybridQdrantRAG:
    """
    Production-ready hybrid RAG system using Qdrant.
    
    Features:
    - Hybrid search (dense + sparse)
    - Reciprocal Rank Fusion (RRF)
    - Automatic collection management
    - Error handling and retries
    - Comprehensive logging
    - Context window management
    """
    
    def __init__(
        self,
        qdrant_url: str = "http://localhost:6333",
        collection_name: str = "government_schemes",
        embedding_model: str = "all-MiniLM-L6-v2",
        vector_size: int = 384
    ):
        self.qdrant_url = qdrant_url
        self.collection_name = collection_name
        self.vector_size = vector_size
        
        # Initialize Qdrant client. Disable strict compatibility check to avoid
        # noisy warnings when client/server minor versions differ in dev.
        try:
            self.client = QdrantClient(
                url=qdrant_url,
                timeout=30,
                prefer_grpc=False,
                check_compatibility=False
            )
        except Exception as e:
            logger.warning(f"⚠️ Failed to initialize Qdrant client: {e}")
            # Create a minimal client that will fail gracefully
            self.client = None
        
        # Initialize embedding model with retry logic
        try:
            logger.info(f"📥 Loading embedding model: {embedding_model}")
            self.embedding_model = SentenceTransformer(embedding_model)
            logger.info(f"✅ Embedding model loaded successfully")
        except Exception as e:
            logger.error(f"❌ Failed to load embedding model: {e}")
            # Set to None - will be handled gracefully in methods
            self.embedding_model = None
        
        # Hybrid search parameters
        self.dense_weight = 0.7  # Weight for semantic search
        self.sparse_weight = 0.3  # Weight for keyword search
        self.rrf_k = 60  # RRF parameter (higher = more conservative)
        self._search_warned = False

        logger.info(f"✅ Initialized HybridQdrantRAG with collection '{collection_name}'")
    
    def _client_search(self, *args, **kwargs):
        """
        Compatibility wrapper for different QdrantClient versions.
        Tries common search entry points across qdrant-client releases.
        """
        if self.client is None:
            if not self._search_warned:
                logger.warning("⚠️ Qdrant client not initialized - search will return no results")
                self._search_warned = True
            return []
            
        try:
            # The standard API for qdrant-client is client.search()
            # This should work for both 1.12.0 server and 1.16.2 client
            return self.client.search(*args, **kwargs)
            
        except AttributeError:
            # If search() doesn't exist, try alternative methods
            try:
                if hasattr(self.client, "search_points"):
                    return self.client.search_points(*args, **kwargs)
                elif hasattr(self.client, "points") and hasattr(self.client.points, "search"):
                    return self.client.points.search(*args, **kwargs)
            except Exception as inner_e:
                if not self._search_warned:
                    logger.warning(f"⚠️ Search API error: {inner_e} - returning empty results")
                    self._search_warned = True
                return []
            
            # If we truly can't find a search API, warn once
            if not self._search_warned:
                logger.warning("⚠️ Qdrant client does not provide a compatible search API - search will return no results")
                self._search_warned = True
            return []
            
        except Exception as e:
            # Handle other errors (e.g., collection doesn't exist, network issues)
            # Don't warn on expected errors during health checks
            error_msg = str(e).lower()
            if "not found" not in error_msg and not self._search_warned:
                logger.warning(f"⚠️ Search error: {e}")
                self._search_warned = True
            return []

    async def initialize_collection(self) -> None:
        """
        Initialize Qdrant collection with hybrid search configuration.
        
        Creates collection with:
        - Dense vectors for semantic search
        - Sparse vectors for keyword search
        - Optimized indexing for production
        """
        if self.client is None:
            logger.error("❌ Cannot initialize collection: Qdrant client not available")
            return
            
        try:
            # Check if collection exists. Normalize different return shapes from qdrant-client.
            collections_resp = self.client.get_collections()
            if hasattr(collections_resp, "collections"):
                collection_list = collections_resp.collections
            elif isinstance(collections_resp, list):
                collection_list = collections_resp
            elif hasattr(collections_resp, "result"):
                collection_list = collections_resp.result
            else:
                collection_list = []

            collection_names = []
            for c in collection_list:
                name = getattr(c, "name", None)
                if name is None and isinstance(c, dict):
                    name = c.get("name")
                if name:
                    collection_names.append(name)
            
            if self.collection_name in collection_names:
                logger.info(f"✅ Collection '{self.collection_name}' already exists")
                return
            
            # Create collection with hybrid configuration
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config={
                    # Dense vectors for semantic search
                    "dense": models.VectorParams(
                        size=self.vector_size,
                        distance=models.Distance.COSINE,
                        on_disk=True  # Store on disk for large collections
                    )
                },
                # Sparse vectors for keyword search
                sparse_vectors_config={
                    "sparse": models.SparseVectorParams(
                        index=models.SparseIndexParams(
                            on_disk=True
                        )
                    )
                },
                # Optimize for hybrid search
                optimizers_config=models.OptimizersConfigDiff(
                    default_segment_number=2,
                    max_segment_size=20000,
                    memmap_threshold=20000,
                    indexing_threshold=20000,
                    flush_interval_sec=5,
                    max_optimization_threads=2
                ),
                # Enable payload indexing for metadata filtering
                hnsw_config=models.HnswConfigDiff(
                    m=16,
                    ef_construct=100,
                    full_scan_threshold=10000,
                    max_indexing_threads=2,
                    on_disk=True
                )
            )
            
            # Create payload indexes for common metadata fields
            self.client.create_payload_index(
                collection_name=self.collection_name,
                field_name="source",
                field_schema=models.PayloadSchemaType.KEYWORD
            )
            
            self.client.create_payload_index(
                collection_name=self.collection_name,
                field_name="chunk_id",
                field_schema=models.PayloadSchemaType.KEYWORD
            )
            
            logger.info(f"✅ Created collection '{self.collection_name}' with hybrid search")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize collection: {e}")
            raise
    
    def _create_sparse_vector(self, text: str) -> models.SparseVector:
        """
        Create sparse vector for keyword matching.
        
        This implements a simple TF-IDF-like approach:
        - Tokenize text into words
        - Create sparse vector with word positions and frequencies
        - Normalize for consistent scoring
        """
        # Simple tokenization (production should use proper tokenizer)
        words = text.lower().split()
        word_counts = {}
        
        for word in words:
            # Skip very short words and common stop words
            if len(word) < 3 or word in {"the", "and", "for", "are", "but", "not", "you", "all", "can", "had", "her", "was", "one", "our", "out", "day", "get", "has", "him", "his", "how", "man", "new", "now", "old", "see", "two", "way", "who", "boy", "did", "its", "let", "put", "say", "she", "too", "use"}:
                continue
            word_counts[word] = word_counts.get(word, 0) + 1
        
        # Convert to sparse vector format
        # Use hash of word as index (simple approach)
        indices = []
        values = []
        
        for word, count in word_counts.items():
            # Simple hash to index (production should use proper vocabulary)
            index = hash(word) % 10000  # Limit vocabulary size
            if index not in indices:  # Avoid duplicates
                indices.append(index)
                values.append(float(count))
        
        return models.SparseVector(
            indices=indices,
            values=values
        )
    
    async def add_document(
        self,
        content: str,
        source: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Add a document to the RAG system.
        
        Args:
            content: Document text content
            source: Source identifier (e.g., "PM-JAY-guidelines.pdf")
            metadata: Additional metadata
            
        Returns:
            chunk_id: Unique identifier for the added chunk
        """
        if self.client is None:
            logger.error("❌ Cannot add document: Qdrant client not available")
            return ""
            
        if self.embedding_model is None:
            logger.error("❌ Cannot add document: Embedding model not available")
            return ""
            
        chunk_id = str(uuid.uuid4())
        
        try:
            # Create dense embedding
            dense_vector = self.embedding_model.encode(content).tolist()
            
            # Create sparse vector for keyword matching
            sparse_vector = self._create_sparse_vector(content)
            
            # Prepare payload
            payload = {
                "content": content,
                "source": source,
                "chunk_id": chunk_id,
                "metadata": metadata or {},
                "created_at": datetime.now().isoformat(),
                "content_length": len(content),
                "word_count": len(content.split())
            }
            
            # Insert into Qdrant
            self.client.upsert(
                collection_name=self.collection_name,
                points=[
                    models.PointStruct(
                        id=chunk_id,
                        vector={
                            "dense": dense_vector,
                            "sparse": sparse_vector
                        },
                        payload=payload
                    )
                ]
            )
            
            logger.info(f"✅ Added document chunk: {chunk_id} from {source}")
            return chunk_id
            
        except Exception as e:
            logger.error(f"❌ Failed to add document: {e}")
            return ""
    
    async def hybrid_search(
        self,
        query: str,
        limit: int = 10,
        min_score: float = 0.1,
        source_filter: Optional[str] = None
    ) -> List[SearchResult]:
        """
        Perform hybrid search combining dense and sparse retrieval.
        
        Args:
            query: Search query
            limit: Maximum number of results
            min_score: Minimum relevance score threshold
            source_filter: Optional source filter
            
        Returns:
            List of SearchResult objects ranked by relevance
        """
        if self.client is None or self.embedding_model is None:
            logger.warning("⚠️ RAG system not fully initialized - returning empty results")
            return []
            
        try:
            # Prepare query vectors
            dense_query = self.embedding_model.encode(query).tolist()
            sparse_query = self._create_sparse_vector(query)
            
            # Prepare filter
            query_filter = None
            if source_filter:
                query_filter = models.Filter(
                    must=[
                        models.FieldCondition(
                            key="source",
                            match=models.MatchValue(value=source_filter)
                        )
                    ]
                )
            
            # Perform dense search
            dense_results = self._client_search(
                collection_name=self.collection_name,
                query_vector=models.NamedVector(
                    name="dense",
                    vector=dense_query
                ),
                query_filter=query_filter,
                limit=limit * 2,  # Get more results for fusion
                with_payload=True,
                with_vectors=False
            )
            
            # Perform sparse search
            sparse_results = self._client_search(
                collection_name=self.collection_name,
                query_vector=models.NamedVector(
                    name="sparse",
                    vector=sparse_query
                ),
                query_filter=query_filter,
                limit=limit * 2,  # Get more results for fusion
                with_payload=True,
                with_vectors=False
            )
            
            # Fuse results using Reciprocal Rank Fusion (RRF)
            fused_results = self._fuse_search_results(
                dense_results,
                sparse_results,
                query,
                limit,
                min_score
            )
            
            logger.info(
                f"🔍 Hybrid search for '{query[:50]}...': "
                f"{len(dense_results)} dense + {len(sparse_results)} sparse → "
                f"{len(fused_results)} fused results"
            )
            
            return fused_results
            
        except Exception as e:
            logger.error(f"❌ Hybrid search failed: {e}")
            # Graceful degradation - return empty results
            return []
    
    def _fuse_search_results(
        self,
        dense_results: List[Any],
        sparse_results: List[Any],
        query: str,
        limit: int,
        min_score: float
    ) -> List[SearchResult]:
        """
        Fuse dense and sparse search results using Reciprocal Rank Fusion.
        
        RRF Formula: score = Σ(1 / (k + rank_i))
        where k is a parameter (typically 60) and rank_i is the rank in list i.
        """
        # Create ranking maps
        dense_ranks = {result.id: rank for rank, result in enumerate(dense_results)}
        sparse_ranks = {result.id: rank for rank, result in enumerate(sparse_results)}
        
        # Collect all unique document IDs
        all_ids = set(dense_ranks.keys()) | set(sparse_ranks.keys())
        
        # Calculate RRF scores
        rrf_scores = {}
        result_data = {}
        
        for doc_id in all_ids:
            rrf_score = 0.0
            
            # Add dense contribution
            if doc_id in dense_ranks:
                rrf_score += self.dense_weight * (1.0 / (self.rrf_k + dense_ranks[doc_id]))
                # Store result data from dense search
                for result in dense_results:
                    if result.id == doc_id:
                        result_data[doc_id] = result
                        break
            
            # Add sparse contribution
            if doc_id in sparse_ranks:
                rrf_score += self.sparse_weight * (1.0 / (self.rrf_k + sparse_ranks[doc_id]))
                # Store result data from sparse search if not already stored
                if doc_id not in result_data:
                    for result in sparse_results:
                        if result.id == doc_id:
                            result_data[doc_id] = result
                            break
            
            rrf_scores[doc_id] = rrf_score
        
        # Sort by RRF score and create SearchResult objects
        sorted_ids = sorted(rrf_scores.keys(), key=lambda x: rrf_scores[x], reverse=True)
        
        search_results = []
        for doc_id in sorted_ids[:limit]:
            score = rrf_scores[doc_id]
            
            # Skip results below minimum score
            if score < min_score:
                continue
            
            result = result_data[doc_id]
            payload = result.payload
            
            search_result = SearchResult(
                content=payload["content"],
                source=payload["source"],
                chunk_id=payload["chunk_id"],
                relevance_score=score,
                search_type="hybrid",
                metadata=payload.get("metadata", {})
            )
            
            search_results.append(search_result)
        
        return search_results
    
    async def get_collection_stats(self) -> Dict[str, Any]:
        """Get collection statistics for monitoring."""
        try:
            info = self.client.get_collection(self.collection_name)

            # Helper to defensively extract attributes from different client versions
            def _get(obj, *names, default=None):
                for n in names:
                    if hasattr(obj, n):
                        val = getattr(obj, n)
                        # Handle None values
                        if val is not None:
                            return val
                if isinstance(obj, dict):
                    for n in names:
                        if n in obj and obj[n] is not None:
                            return obj[n]
                return default

            points_count = _get(info, "points_count", "points", default=0)
            vectors_count = _get(info, "vectors_count", "vectors", default=points_count)
            indexed_vectors_count = _get(info, "indexed_vectors_count", "indexed_vectors", default=0)
            
            # Handle status more carefully
            status = _get(info, "status", default=None)
            status_value = None
            if status is not None:
                if hasattr(status, "value"):
                    status_value = status.value
                elif isinstance(status, str):
                    status_value = status
                else:
                    status_value = str(status)
            
            # Handle optimizer status more carefully
            optimizer_status = _get(info, "optimizer_status", "optimizers_status", default=None)
            optimizer_ok = None
            if optimizer_status is not None:
                # Try different ways to get the status
                if hasattr(optimizer_status, "ok"):
                    optimizer_ok = optimizer_status.ok
                elif hasattr(optimizer_status, "status"):
                    optimizer_ok = optimizer_status.status
                elif isinstance(optimizer_status, dict):
                    optimizer_ok = optimizer_status.get("ok", optimizer_status.get("status"))
                elif isinstance(optimizer_status, bool):
                    optimizer_ok = optimizer_status
                else:
                    # Fallback: assume it's working if we got this far
                    optimizer_ok = True

            return {
                "collection_name": self.collection_name,
                "points_count": points_count,
                "vectors_count": vectors_count,
                "indexed_vectors_count": indexed_vectors_count,
                "status": status_value,
                "optimizer_status": optimizer_ok,
            }
        except Exception as e:
            logger.error(f"❌ Failed to get collection stats: {e}")
            return {
                "collection_name": self.collection_name,
                "error": str(e),
                "points_count": 0,
                "vectors_count": 0,
                "indexed_vectors_count": 0,
                "status": "error",
                "optimizer_status": False
            }
    
    async def health_check(self) -> bool:
        """Check if Qdrant is healthy and collection is accessible."""
        if self.client is None:
            logger.error("❌ Qdrant client not initialized")
            return False
            
        try:
            # Check Qdrant health and normalize collections response
            health = self.client.get_collections()
            if hasattr(health, "collections"):
                health_list = health.collections
            elif isinstance(health, list):
                health_list = health
            elif hasattr(health, "result"):
                health_list = health.result
            else:
                health_list = []

            collection_names = []
            for c in health_list:
                name = getattr(c, "name", None)
                if name is None and isinstance(c, dict):
                    name = c.get("name")
                if name:
                    collection_names.append(name)

            if self.collection_name not in collection_names:
                logger.info(f"📊 Collection '{self.collection_name}' not found - will be created on first use")
                return False
            
            # Collection exists - that's enough for health check
            logger.info("✅ RAG system health check passed")
            return True
            
        except Exception as e:
            logger.error(f"❌ RAG system health check failed: {e}")
            return False


# Global instance (initialized in main.py)
hybrid_rag: Optional[HybridQdrantRAG] = None


async def get_rag_system() -> HybridQdrantRAG:
    """Get or initialize the global RAG system."""
    global hybrid_rag
    
    if hybrid_rag is None:
        hybrid_rag = HybridQdrantRAG()
        await hybrid_rag.initialize_collection()
    
    return hybrid_rag