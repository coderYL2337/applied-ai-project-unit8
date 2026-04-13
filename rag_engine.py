"""
RAG (Retrieval-Augmented Generation) engine for the Glitchy Guesser AI Coach.

Loads strategy documents from the knowledge/ directory, builds a FAISS vector
index using Gemini embeddings, retrieves relevant chunks for a given game
state, and generates coaching advice via Google Gemini.
"""

import logging
import os
import pathlib
from typing import Optional

import faiss
import numpy as np
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

logger = logging.getLogger(__name__)

KNOWLEDGE_DIR = pathlib.Path(__file__).parent / "knowledge"
EMBED_MODEL = "gemini-embedding-001"
CHAT_MODEL = "gemma-3-1b-it"
CHUNK_SIZE = 600  # characters per chunk (approx)
CHUNK_OVERLAP = 100
TOP_K = 3


# ---------------------------------------------------------------------------
# Document loading & chunking
# ---------------------------------------------------------------------------

def load_documents(directory: pathlib.Path = KNOWLEDGE_DIR) -> list[dict]:
    """Read all .md files from *directory* and return a list of dicts with
    'source' and 'text' keys."""
    docs = []
    for path in sorted(directory.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        docs.append({"source": path.name, "text": text})
    return docs


def chunk_text(text: str, source: str,
               chunk_size: int = CHUNK_SIZE,
               overlap: int = CHUNK_OVERLAP) -> list[dict]:
    """Split *text* into overlapping chunks, preserving paragraph boundaries
    when possible."""
    paragraphs = text.split("\n\n")
    chunks: list[dict] = []
    current = ""

    for para in paragraphs:
        if len(current) + len(para) + 2 > chunk_size and current:
            chunks.append({"source": source, "text": current.strip()})
            # keep overlap from end of current chunk
            current = current[-overlap:] + "\n\n" + para
        else:
            current = (current + "\n\n" + para) if current else para

    if current.strip():
        chunks.append({"source": source, "text": current.strip()})

    return chunks


def prepare_chunks(directory: pathlib.Path = KNOWLEDGE_DIR) -> list[dict]:
    """Load and chunk all documents."""
    docs = load_documents(directory)
    all_chunks: list[dict] = []
    for doc in docs:
        all_chunks.extend(chunk_text(doc["text"], doc["source"]))
    return all_chunks


# ---------------------------------------------------------------------------
# Embedding helpers
# ---------------------------------------------------------------------------

def get_gemini_client() -> genai.Client:
    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        raise EnvironmentError(
            "Set the GEMINI_API_KEY environment variable to use the AI Coach."
        )
    return genai.Client(api_key=api_key)


def embed_texts(client: genai.Client, texts: list[str]) -> np.ndarray:
    """Return an (N, dim) float32 numpy array of embeddings."""
    response = client.models.embed_content(
        model=EMBED_MODEL,
        contents=texts,
    )
    vectors = [e.values for e in response.embeddings]
    return np.array(vectors, dtype="float32")


# ---------------------------------------------------------------------------
# FAISS index
# ---------------------------------------------------------------------------

class KnowledgeIndex:
    """Thin wrapper around a FAISS index + chunk metadata."""

    def __init__(self, chunks: list[dict], vectors: np.ndarray):
        self.chunks = chunks
        dim = vectors.shape[1]
        self.index = faiss.IndexFlatL2(dim)
        self.index.add(vectors)

    def search(self, query_vec: np.ndarray, k: int = TOP_K) -> list[dict]:
        distances, indices = self.index.search(query_vec, k)
        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx < 0:
                continue
            results.append({
                "text": self.chunks[idx]["text"],
                "source": self.chunks[idx]["source"],
                "distance": float(dist),
            })
        return results


# ---------------------------------------------------------------------------
# High-level public API
# ---------------------------------------------------------------------------

_cached_index: Optional[KnowledgeIndex] = None
_cached_client: Optional[genai.Client] = None


def _get_or_build_index() -> tuple[genai.Client, KnowledgeIndex]:
    """Build (or return cached) client + FAISS index."""
    global _cached_index, _cached_client
    if _cached_index is not None and _cached_client is not None:
        return _cached_client, _cached_index

    client = get_gemini_client()
    chunks = prepare_chunks()
    if not chunks:
        raise RuntimeError("No knowledge documents found in knowledge/ directory.")
    texts = [c["text"] for c in chunks]
    vectors = embed_texts(client, texts)
    _cached_index = KnowledgeIndex(chunks, vectors)
    _cached_client = client
    return client, _cached_index


def build_game_query(difficulty: str, history: list, attempts_left: int,
                     last_outcome: str | None,
                     outcome_history: list | None = None) -> str:
    """Convert current game state into a natural-language retrieval query."""
    parts = [f"Playing on {difficulty} difficulty."]
    if history and outcome_history and len(history) == len(outcome_history):
        feedback = ", ".join(
            f"{g} → {o}" for g, o in zip(history, outcome_history)
        )
        parts.append(f"Guess history with feedback: {feedback}.")
    elif history:
        parts.append(f"Guess history so far: {history}.")
    parts.append(f"Attempts remaining: {attempts_left}.")
    if last_outcome:
        parts.append(f"Last feedback: {last_outcome}.")
    if attempts_left <= 2:
        parts.append("Running low on attempts, need urgent strategy help.")
    if not history:
        parts.append("Just started the game, need opening strategy.")
    return " ".join(parts)


def get_coaching_tip(difficulty: str, history: list, attempts_left: int,
                     last_outcome: str | None, low: int, high: int,
                     outcome_history: list | None = None) -> str:
    """Retrieve relevant strategy chunks and generate a personalized coaching
    tip using the LLM.  Returns the tip string, or an error message."""
    try:
        # Compute narrowed range from feedback history
        current_low = low
        current_high = high
        if history and outcome_history and len(history) == len(outcome_history):
            for g, o in zip(history, outcome_history):
                if isinstance(g, int):
                    if o == "Too High":
                        current_high = min(current_high, g - 1)
                    elif o == "Too Low":
                        current_low = max(current_low, g + 1)

        # If the range is narrowed to 1-2 numbers, give a direct tip
        if current_low == current_high:
            logger.info("Deterministic shortcut: range narrowed to single value %d", current_low)
            return (
                f"Based on your guesses, the secret number can only be "
                f"**{current_low}**. Try it!"
            )
        if current_high - current_low <= 2:
            mid = (current_low + current_high) // 2
            logger.info("Deterministic shortcut: range %d–%d, suggesting %d", current_low, current_high, mid)
            return (
                f"You've narrowed it down to {current_low}–{current_high}. "
                f"Try **{mid}** to zero in!"
            )

        client, ki = _get_or_build_index()

        query = build_game_query(difficulty, history, attempts_left,
                                last_outcome, outcome_history)
        logger.info("RAG query: %s", query)
        query_vec = embed_texts(client, [query])
        results = ki.search(query_vec, k=TOP_K)
        logger.info("Retrieved %d chunks (distances: %s)",
                    len(results), [round(r['distance'], 3) for r in results])

        context_block = "\n---\n".join(r["text"] for r in results)

        system_prompt = (
            "You are a friendly, concise AI coach for a number-guessing game. "
            "Use ONLY the strategy knowledge provided below to give the player "
            "a short, actionable tip (2-3 sentences max). Do not reveal or guess "
            "the secret number. Reference specific strategies when relevant.\n\n"
            "CRITICAL RULES:\n"
            "- 'Too High' means the guess was ABOVE the secret, so the secret "
            "is LOWER. The player must guess a SMALLER number next.\n"
            "- 'Too Low' means the guess was BELOW the secret, so the secret "
            "is HIGHER. The player must guess a LARGER number next.\n"
            f"- The secret number is between {low} and {high}. NEVER suggest "
            f"a number outside {low}–{high}.\n"
            "- Any number you suggest MUST respect ALL previous feedback."
        )

        # Build a guess-by-guess feedback summary for the LLM
        if history and outcome_history and len(history) == len(outcome_history):
            feedback_lines = []
            for g, o in zip(history, outcome_history):
                feedback_lines.append(f"  Guess {g} → {o}")
            feedback_str = "\n".join(feedback_lines)
        else:
            feedback_str = str(history)

        user_prompt = (
            f"### Instructions\n{system_prompt}\n\n"
            f"### Retrieved Strategy Knowledge\n{context_block}\n\n"
            f"### Current Game State\n"
            f"- Difficulty: {difficulty} (valid range: {low}–{high})\n"
            f"- Guess history with feedback:\n{feedback_str}\n"
            f"- Narrowed range based on feedback: {current_low}–{current_high}\n"
            f"- Attempts remaining: {attempts_left}\n\n"
            f"The secret number MUST be between {current_low} and {current_high}. "
            "Suggest a number in the MIDDLE of that narrowed range. "
            "Give the player a helpful coaching tip."
        )

        chat_response = client.models.generate_content(
            model=CHAT_MODEL,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                temperature=0.7,
                max_output_tokens=200,
            ),
        )

        tip = chat_response.text.strip()
        sources = sorted({r["source"] for r in results})
        logger.info("RAG sources used: %s", sources)
        return tip

    except EnvironmentError:
        return "⚠️ Set your GEMINI_API_KEY environment variable to enable the AI Coach."
    except Exception as exc:
        logger.exception("RAG coaching tip failed")
        return f"⚠️ AI Coach unavailable: {exc}"


def reset_index_cache():
    """Clear cached index (useful for testing)."""
    global _cached_index, _cached_client
    _cached_index = None
    _cached_client = None
