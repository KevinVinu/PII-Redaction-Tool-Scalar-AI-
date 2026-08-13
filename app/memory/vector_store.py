import os
import shutil
from typing import List, Dict, Any, Optional, Tuple
from app.config import settings, logger

class VectorEntityMemory:
    """Vector store for semantic entity retrieval and alias matching using Chroma."""

    def __init__(self, collection_name: str = "entity_pii_memory"):
        self.collection_name = collection_name
        self.is_available = False
        self._client = None
        self._collection = None
        self._embedding_model = None

        try:
            import chromadb
            # Initialize chromadb in-memory / persistent client
            self._client = chromadb.EphemeralClient()
            self._collection = self._client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"}
            )
            self.is_available = True
            logger.info("Chroma vector entity memory initialized successfully.")
        except Exception as e:
            logger.warning(f"Chroma initialization error: {e}. Vector search will run in cosine similarity fallback.")
            self.is_available = False

    def add_entity(self, entity_id: str, canonical_value: str, entity_type: str, metadata: Optional[Dict[str, Any]] = None):
        """Index an entity into the vector store."""
        if not self.is_available or not self._collection:
            return

        meta = metadata or {}
        meta.update({
            "entity_id": entity_id,
            "canonical_value": canonical_value,
            "entity_type": entity_type
        })

        try:
            # Add canonical value
            self._collection.upsert(
                ids=[f"{entity_id}_canonical"],
                documents=[canonical_value],
                metadatas=[meta]
            )
        except Exception as e:
            logger.debug(f"Failed to upsert entity to vector store: {e}")

    def add_alias(self, entity_id: str, alias_value: str, entity_type: str):
        """Index an alias into the vector store."""
        if not self.is_available or not self._collection:
            return

        try:
            self._collection.upsert(
                ids=[f"{entity_id}_alias_{hash(alias_value)}"],
                documents=[alias_value],
                metadatas=[{
                    "entity_id": entity_id,
                    "canonical_value": alias_value,
                    "entity_type": entity_type
                }]
            )
        except Exception as e:
            logger.debug(f"Failed to upsert alias to vector store: {e}")

    def search_similar(
        self,
        query: str,
        entity_type: Optional[str] = None,
        top_k: int = 3
    ) -> List[Tuple[str, float, Dict[str, Any]]]:
        """
        Search for semantically similar entities.
        Returns list of (canonical_value, similarity_score, metadata).
        """
        if not self.is_available or not self._collection or not query.strip():
            return []

        try:
            where_clause = {"entity_type": entity_type.upper()} if entity_type else None
            results = self._collection.query(
                query_texts=[query],
                n_results=top_k,
                where=where_clause
            )

            matches = []
            if results and "documents" in results and results["documents"]:
                docs = results["documents"][0]
                distances = results["distances"][0] if "distances" in results and results["distances"] else [0.0] * len(docs)
                metas = results["metadatas"][0] if "metadatas" in results and results["metadatas"] else [{}] * len(docs)

                for doc, dist, meta in zip(docs, distances, metas):
                    # Cosine distance in Chroma: similarity = 1.0 - distance
                    sim = max(0.0, 1.0 - dist)
                    matches.append((doc, sim, meta))

            return matches
        except Exception as e:
            logger.debug(f"Vector search error: {e}")
            return []
