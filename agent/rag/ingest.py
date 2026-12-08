from __future__ import annotations

import hashlib
from typing import List, Dict, Any

from agent.rag.base import DocChunk, VectorStore


def chunk_text(text: str, max_chars: int = 1000, overlap: int = 100) -> List[str]:
    """Split text into overlapping chunks for RAG ingestion."""
    if len(text) <= max_chars:
        return [text]

    chunks: List[str] = []
    start = 0
    while start < len(text):
        end = start + max_chars
        chunk = text[start:end]
        chunks.append(chunk)
        start += max_chars - overlap
        if start <= 0:
            break
    return chunks


def ingest_document(text: str, source_id: str, trust_level: str, vector_store: VectorStore) -> List[DocChunk]:
    """Parse a document into chunks and add to the vector store."""
    chunks_text = chunk_text(text)
    created: List[DocChunk] = []

    for i, chunk_text_item in enumerate(chunks_text):
        h = hashlib.sha256(chunk_text_item.encode("utf-8")).hexdigest()
        chunk = DocChunk(
            id=f"{source_id}::chunk::{i}",
            text=chunk_text_item,
            source_id=source_id,
            trust_level=trust_level,
            doc_hash=h,
        )
        created.append(chunk)

    vector_store.add_chunks(created)
    return created