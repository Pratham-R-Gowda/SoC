from __future__ import annotations

import json
import hashlib
from typing import List, Dict, Any, Optional, Tuple

from sklearn.feature_extraction.text import TfidfVectorizer
from agent.rag.base import VectorStore, DocChunk


class TfidfVectorStore(VectorStore):
    """TF-IDF based vector store for RAG.

    Chunks carry source_id, trust_level, doc_hash.
    Relevance is computed via cosine similarity with TF-IDF.
    """

    def __init__(self, trust_filter: Optional[str] = None) -> None:
        self.trust_filter = trust_filter  # e.g. "curated"
        self._vectorizer = TfidfVectorizer(stop_words="english")
        self._chunks: List[DocChunk] = []
        self._matrix = None
        self._texts: List[str] = []
        self._initialized = False

    def _ensure_matrix(self) -> None:
        if not self._chunks:
            self._matrix = None
            return
        if not self._initialized:
            self._texts = [c.text for c in self._chunks]
            self._vectorizer.fit(self._texts)
            self._matrix = self._vectorizer.transform(self._texts)
            self._initialized = True

    def add_chunks(self, chunks: List[DocChunk]) -> None:
        for c in chunks:
            # Compute doc hash (sha256 of text content)
            h = hashlib.sha256(c.text.encode("utf-8")).hexdigest()
            c.doc_hash = h
        self._chunks.extend(chunks)
        self._initialized = False  # recompute on next _ensure_matrix call

    def query(self, query_text: str, top_k: int = 5, trust_filter: Optional[str] = None) -> List[Tuple[DocChunk, float]]:
        trust_filter = trust_filter or self.trust_filter
        self._ensure_matrix()

        if not self._chunks or self._matrix is None or self._matrix.shape[0] == 0:
            return []

        # Build query vector
        query_vec = self._vectorizer.transform([query_text])

        # Compute cosine similarities
        from sklearn.metrics.pairwise import cosine_similarity
        sims = cosine_similarity(query_vec, self._matrix)[0]

        # Pair chunks with scores
        scored: List[Tuple[DocChunk, float]] = list(zip(self._chunks, sims))

        # Apply trust filter if specified
        if trust_filter:
            scored = [(c, s) for c, s in scored if c.trust_level == trust_filter]

        # Sort by score descending, take top_k
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_k]

    def get_chunk(self, chunk_id: str) -> Optional[DocChunk]:
        for c in self._chunks:
            if c.id == chunk_id:
                return c
        return None