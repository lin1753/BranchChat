"""Memory service for managing memory_chunks with vector retrieval."""

import uuid

from sqlalchemy.orm import Session

from app.core.logging import logger
from app.models.memory_chunk import MemoryChunk
from app.services.embedding_service import init_embedding_service


class MemoryService:
    """Service for writing and retrieving memory chunks with embedding similarity."""

    def __init__(self, db: Session):
        self.db = db

    def create_memory_chunk(
        self,
        repo_id: uuid.UUID,
        content: str,
        chunk_type: str = "memory",
        snapshot_id: uuid.UUID | None = None,
        metadata: dict | None = None,
    ) -> MemoryChunk:
        """Create a single memory chunk.

        Args:
            repo_id: Repository ID
            content: Text content of the memory chunk
            chunk_type: Type of chunk (memory, event, person, etc.)
            snapshot_id: Source snapshot ID (optional)
            metadata: Additional metadata dict

        Returns:
            Created MemoryChunk
        """
        chunk = MemoryChunk(
            repo_id=repo_id,
            snapshot_id=snapshot_id,
            chunk_type=chunk_type,
            content=content,
            metadata=metadata or {},
        )
        self.db.add(chunk)
        self.db.commit()
        self.db.refresh(chunk)
        return chunk

    def create_memory_chunks_from_snapshot(
        self,
        repo_id: uuid.UUID,
        snapshot_id: uuid.UUID,
        snapshot_data: dict,
    ) -> list[MemoryChunk]:
        """Extract and store memory chunks from snapshot data.

        Parses shared_memory, session_summary, and unresolved_state from
        the snapshot to create individual memory chunks for retrieval.

        Args:
            repo_id: Repository ID
            snapshot_id: Source snapshot ID
            snapshot_data: Full snapshot result dict

        Returns:
            List of created MemoryChunk objects
        """
        chunks = []

        session_summary = snapshot_data.get("session_summary", {})
        shared_memory = snapshot_data.get("shared_memory", {})
        unresolved_state = snapshot_data.get("unresolved_state", {})

        # 1. Session summary as memory
        title = session_summary.get("title", "")
        summary = session_summary.get("summary", "")
        if title or summary:
            content = f"[会话] {title}: {summary}"
            chunk = self.create_memory_chunk(
                repo_id=repo_id,
                content=content,
                chunk_type="session_summary",
                snapshot_id=snapshot_id,
                metadata={"source": "session_summary"},
            )
            chunks.append(chunk)

        # 2. Shared memory entries
        if isinstance(shared_memory, dict):
            for key, value in shared_memory.items():
                if value and isinstance(value, str) and value.strip():
                    content = f"[共享记忆-{key}] {value}"
                    chunk = self.create_memory_chunk(
                        repo_id=repo_id,
                        content=content,
                        chunk_type="shared_memory",
                        snapshot_id=snapshot_id,
                        metadata={"source": "shared_memory", "key": key},
                    )
                    chunks.append(chunk)
                elif isinstance(value, list):
                    for item in value:
                        if item and isinstance(item, str) and item.strip():
                            content = f"[共享记忆-{key}] {item}"
                            chunk = self.create_memory_chunk(
                                repo_id=repo_id,
                                content=content,
                                chunk_type="shared_memory",
                                snapshot_id=snapshot_id,
                                metadata={"source": "shared_memory", "key": key},
                            )
                            chunks.append(chunk)

        # 3. Unresolved state entries
        if isinstance(unresolved_state, dict):
            for key, value in unresolved_state.items():
                if value and isinstance(value, str) and value.strip():
                    content = f"[未解决-{key}] {value}"
                    chunk = self.create_memory_chunk(
                        repo_id=repo_id,
                        content=content,
                        chunk_type="unresolved",
                        snapshot_id=snapshot_id,
                        metadata={"source": "unresolved_state", "key": key},
                    )
                    chunks.append(chunk)

        logger.info(f"Created {len(chunks)} memory chunks from snapshot {snapshot_id}")
        return chunks

    def search_by_text(
        self,
        repo_id: uuid.UUID,
        query: str,
        top_k: int = 5,
        chunk_types: list[str] | None = None,
    ) -> list[dict]:
        """Search memory chunks by semantic similarity to query text.

        Generates embedding for the query text, then retrieves all
        memory chunks for the repo and ranks by cosine similarity.

        Args:
            repo_id: Repository ID
            query: Query text to search by
            top_k: Number of top results to return
            chunk_types: Optional filter by chunk types

        Returns:
            List of dicts with chunk, similarity_score, content
        """
        # Get all memory chunks for the repo
        query_obj = self.db.query(MemoryChunk).filter(
            MemoryChunk.repo_id == repo_id
        )

        if chunk_types:
            query_obj = query_obj.filter(MemoryChunk.chunk_type.in_(chunk_types))

        chunks = query_obj.order_by(MemoryChunk.created_at.desc()).limit(200).all()

        if not chunks:
            return []

        # Generate query embedding
        embedding_service = init_embedding_service()
        query_embedding = embedding_service.embed_single(query)

        # Score each chunk by cosine similarity using content embedding
        chunk_texts = [c.content for c in chunks]
        try:
            chunk_embeddings = embedding_service.embed(chunk_texts)
        except Exception as e:
            logger.warning(f"Failed to generate chunk embeddings for search: {e}")
            # Fallback: text-based filtering (simple substring match)
            results = []
            for chunk in chunks:
                if query.lower() in chunk.content.lower():
                    results.append({
                        "chunk": chunk,
                        "similarity_score": 0.5,
                        "content": chunk.content,
                    })
            results.sort(key=lambda r: r["similarity_score"], reverse=True)
            return results[:top_k]

        # Compute cosine similarity
        scored = []
        for chunk, chunk_emb in zip(chunks, chunk_embeddings):
            score = self._cosine_similarity(query_embedding, chunk_emb)
            scored.append({
                "chunk": chunk,
                "similarity_score": score,
                "content": chunk.content,
            })

        scored.sort(key=lambda r: r["similarity_score"], reverse=True)
        return scored[:top_k]

    def search_by_text_cheap(
        self,
        repo_id: uuid.UUID,
        query: str,
        top_k: int = 5,
        chunk_types: list[str] | None = None,
    ) -> list[dict]:
        """Search memory chunks by text matching (no embedding required).

        Uses PostgreSQL full-text search via ILIKE for fast keyword matching.
        Good fallback when embedding service is unavailable.

        Args:
            repo_id: Repository ID
            query: Query text
            top_k: Number of top results
            chunk_types: Optional filter by chunk types

        Returns:
            List of dicts with chunk and content
        """
        query_obj = self.db.query(MemoryChunk).filter(
            MemoryChunk.repo_id == repo_id
        )

        if chunk_types:
            query_obj = query_obj.filter(MemoryChunk.chunk_type.in_(chunk_types))

        # Simple keyword matching: split query into words and match any
        words = query.split()
        if words:
            from sqlalchemy import or_
            conditions = [
                MemoryChunk.content.ilike(f"%{word}%")
                for word in words
            ]
            query_obj = query_obj.filter(or_(*conditions))

        chunks = query_obj.order_by(MemoryChunk.created_at.desc()).limit(top_k).all()

        return [
            {
                "chunk": chunk,
                "content": chunk.content,
            }
            for chunk in chunks
        ]

    @staticmethod
    def _cosine_similarity(a: list[float], b: list[float]) -> float:
        """Compute cosine similarity between two vectors."""
        import math

        dot = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x * x for x in a))
        norm_b = math.sqrt(sum(x * x for x in b))

        if norm_a == 0 or norm_b == 0:
            return 0.0

        return dot / (norm_a * norm_b)