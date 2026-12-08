"""RAG relevance test.

Verifies that querying "impossible travel" returns the impossible-travel
playbook document as the first/relevant result.
"""
import sys
sys.path.insert(0, r'D:\AINOC')

from agent.rag.tfidf_store import TfidfVectorStore
from agent.rag.ingest import ingest_document


def test_impossible_travel_query_returns_playbook():
    """Query "impossible travel" and verify the playbook is the first result."""
    vs = TfidfVectorStore(trust_filter="curated")

    # Ingest the impossible travel playbook
    playbook_text = open(r'D:\AINOC\agent\rag\docs\impossible_travel_playbook.txt').read()
    chunks = ingest_document(playbook_text, "impossible_travel_playbook", "curated", vs)

    # Query for impossible travel
    results = vs.query("impossible travel", top_k=3)

    assert len(results) > 0, "Should return at least one result for 'impossible travel'"

    # The first result should be from the playbook (highest relevance)
    first_chunk, first_score = results[0]
    assert first_chunk.source_id == "impossible_travel_playbook", \
        f"First result should be from playbook, got {first_chunk.source_id}"
    assert "impossible" in first_chunk.text.lower() or "travel" in first_chunk.text.lower(), \
        "First result should contain impossible travel content"