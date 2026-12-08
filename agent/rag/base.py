from __future__ import annotations
from typing import Protocol, List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class DocChunk:
    id: str
    text: str
    source_id: str  # e.g. playbook_id, doc_uuid
    trust_level: str  # "curated" | "analyst" | "external"
    doc_hash: str
    metadata: Dict[str, Any] = None


class VectorStore(Protocol):
    """Protocol for RAG vector store.

    The agent queries: query_text, top_k, optional trust_filter.
    Returns list of (DocChunk, score) sorted by relevance.
    """

    def query(self, query_text: str, top_k: int = 5, trust_filter: Optional[str] = None) -> List[tuple]:
        """Return (DocChunk, relevance_score) pairs."""
        ...

    def add_chunks(self, chunks: List[DocChunk]) -> None:
        ...

    def get_chunk(self, chunk_id: str) -> Optional[DocChunk]:
        ...