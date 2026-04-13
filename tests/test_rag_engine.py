"""Tests for the RAG engine components."""

import pathlib
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from rag_engine import (
    build_game_query,
    chunk_text,
    load_documents,
    prepare_chunks,
    KnowledgeIndex,
    reset_index_cache,
)


KNOWLEDGE_DIR = pathlib.Path(__file__).parent.parent / "knowledge"


# ---- Document loading ----

def test_load_documents_finds_all_files():
    docs = load_documents(KNOWLEDGE_DIR)
    assert len(docs) >= 5
    sources = {d["source"] for d in docs}
    assert "binary_search_strategy.md" in sources
    assert "common_mistakes.md" in sources


def test_load_documents_returns_nonempty_text():
    docs = load_documents(KNOWLEDGE_DIR)
    for doc in docs:
        assert len(doc["text"]) > 0


# ---- Chunking ----

def test_chunk_text_splits_long_doc():
    long_text = "\n\n".join([f"Paragraph {i}. " * 20 for i in range(10)])
    chunks = chunk_text(long_text, "test.md", chunk_size=200, overlap=50)
    assert len(chunks) > 1
    for c in chunks:
        assert c["source"] == "test.md"
        assert len(c["text"]) > 0


def test_chunk_text_short_doc_single_chunk():
    chunks = chunk_text("Short text.", "test.md")
    assert len(chunks) == 1
    assert chunks[0]["text"] == "Short text."


def test_prepare_chunks_returns_chunks():
    chunks = prepare_chunks(KNOWLEDGE_DIR)
    assert len(chunks) > 5  # multiple docs, each with at least one chunk
    for c in chunks:
        assert "source" in c
        assert "text" in c


# ---- Query building ----

def test_build_game_query_opening():
    q = build_game_query("Normal", [], 8, None)
    assert "Normal" in q
    assert "opening strategy" in q.lower() or "just started" in q.lower()


def test_build_game_query_mid_game():
    q = build_game_query("Hard", [25, 37], 3, "Too High")
    assert "Hard" in q
    assert "25" in q
    assert "Too High" in q


def test_build_game_query_low_attempts():
    q = build_game_query("Easy", [10, 15, 12, 14], 1, "Too Low")
    assert "urgent" in q.lower() or "running low" in q.lower()


# ---- KnowledgeIndex ----

def test_knowledge_index_search():
    chunks = [
        {"source": "a.md", "text": "Binary search is optimal."},
        {"source": "b.md", "text": "Always guess the midpoint."},
        {"source": "c.md", "text": "Random guessing is bad."},
    ]
    # Use small random vectors to test indexing/search mechanics
    dim = 8
    vectors = np.random.rand(3, dim).astype("float32")
    ki = KnowledgeIndex(chunks, vectors)

    query_vec = np.random.rand(1, dim).astype("float32")
    results = ki.search(query_vec, k=2)
    assert len(results) == 2
    assert "text" in results[0]
    assert "source" in results[0]
    assert "distance" in results[0]


# ---- Integration (mocked Gemini) ----

@patch("rag_engine.get_gemini_client")
@patch("rag_engine.embed_texts")
def test_get_coaching_tip_returns_string(mock_embed, mock_client):
    from rag_engine import get_coaching_tip
    reset_index_cache()

    # Mock embeddings: return small vectors
    dim = 8
    chunks = prepare_chunks(KNOWLEDGE_DIR)
    mock_embed.return_value = np.random.rand(len(chunks), dim).astype("float32")

    # On second call (query embedding), return a single vector
    def embed_side_effect(client, texts):
        return np.random.rand(len(texts), dim).astype("float32")
    mock_embed.side_effect = embed_side_effect

    # Mock chat completion
    mock_response = MagicMock()
    mock_response.text = "Try guessing the midpoint!"
    client_instance = MagicMock()
    client_instance.models.generate_content.return_value = mock_response
    mock_client.return_value = client_instance

    tip = get_coaching_tip("Normal", [50], 7, "Too High", 1, 100)
    assert isinstance(tip, str)
    assert len(tip) > 0
    assert "midpoint" in tip.lower()
    reset_index_cache()


def test_get_coaching_tip_no_api_key():
    """Without GEMINI_API_KEY, should return a graceful error message."""
    from rag_engine import get_coaching_tip
    reset_index_cache()

    with patch.dict("os.environ", {"GEMINI_API_KEY": ""}):
        tip = get_coaching_tip("Normal", [], 8, None, 1, 100)
        assert "GEMINI_API_KEY" in tip
    reset_index_cache()
