# Game Glitch Investigator — AI-Coached Number Guessing Game

## Original Project (Modules 1–3)

This project started as **Game Glitch Investigator: The Impossible Guesser**, a deliberately broken Streamlit number-guessing game used to practice debugging AI-generated code. The original goals were to find and fix bugs (reversed hints, state resets, lagging debug history), refactor logic into testable modules, and write pytest tests proving correctness.

---

## Title and Summary

**Game Glitch Investigator** is a Streamlit-based number-guessing game enhanced with a **Retrieval-Augmented Generation (RAG) AI Coach**. The player picks a difficulty level, guesses a secret number, and receives higher/lower hints. At any point, they can click "Get Strategy Tip" to receive a personalized coaching tip powered by a knowledge base of game strategies and a Gemini LLM.

**Why it matters:** This project demonstrates how RAG can be integrated into a live, interactive application — not just a standalone script. The AI Coach reads the player's actual game state (guess history, feedback, remaining attempts), retrieves relevant strategy documents, and generates contextual advice that changes every turn.

---

## Architecture Overview

See [SYSTEM_DIAGRAM.md](SYSTEM_DIAGRAM.md) for the full Mermaid diagram.

The system has five main components:

| Component | File(s) | Role |
|-----------|---------|------|
| **Streamlit UI** | `app.py` | Player-facing interface: difficulty selector, guess input, hint display, score, AI Coach button |
| **Game Logic** | `logic_utils.py` | Pure functions: validate input, compare guess to secret, compute score, set difficulty range |
| **RAG Engine** | `rag_engine.py` | Full RAG pipeline: narrow range from feedback, embed query, retrieve strategy chunks via FAISS, generate coaching tip via LLM |
| **Knowledge Base** | `knowledge/*.md` | 6 strategy documents: binary search, range narrowing, difficulty tips, score optimization, common mistakes, game rules |
| **Tests** | `tests/` | 15 pytest tests covering game logic and the entire RAG pipeline (with mocked API calls) |

**Data flow:**

1. Player submits a guess → `parse_guess()` validates → `check_guess()` compares to secret → hint returned to UI
2. Player clicks "Get Strategy Tip" → game state sent to RAG engine:
   - **Shortcut path:** If feedback narrows the range to ≤ 2 numbers, a deterministic tip is returned instantly (no LLM call)
   - **RAG path:** Game state → retrieval query → Gemini embedding → FAISS top-3 search → LLM generates a coaching tip grounded in retrieved strategy knowledge

---

## Setup Instructions

### Prerequisites

- Python 3.10+
- A [Google AI Studio](https://aistudio.google.com/apikey) API key (free tier works)

### Step-by-step

```bash
# 1. Clone the repository
git clone <your-repo-url>
cd applied-ai-project-unit8

# 2. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate   # macOS/Linux
# .venv\Scripts\activate    # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set your API key (create a .env file)
echo 'GEMINI_API_KEY=your-key-here' > .env

# 5. Run the app
python -m streamlit run app.py

# 6. Run tests (no API key needed — uses mocked calls)
pytest tests/ -v
```

---

## Sample Interactions

### Example 1: Opening Strategy (Normal mode, no guesses yet)

**Game state:** Normal difficulty (1–100), 0 guesses, 8 attempts remaining

**Player clicks "Get Strategy Tip" →**

> *"Start with 50 — the midpoint of your 1–100 range. This binary search approach eliminates half the possibilities with each guess, and you have 8 attempts, which is more than enough to find any number in this range."*

### Example 2: Mid-Game Coaching (Hard mode, range narrowing)

**Game state:** Hard difficulty (1–50), guesses: [25 → Too High, 12 → Too Low], 3 attempts left

**Player clicks "Get Strategy Tip" →**

> *"You've narrowed it down to 13–24. Try 18 — the midpoint of your remaining range. With 3 attempts left and binary search, you can cover up to 8 numbers, so you're in good shape!"*

### Example 3: Deterministic Shortcut (Easy mode, answer pinpointed)

**Game state:** Easy difficulty (1–20), guesses: [10 → Too Low, 15 → Too High, 13 → Too Low]

**Player clicks "Get Strategy Tip" →**

> *"Based on your guesses, the secret number can only be 14. Try it!"*

This response is computed deterministically in code (no LLM call) since the feedback narrows the range to exactly one number.

---

## Design Decisions

### Why RAG instead of a plain LLM call?

A plain LLM call would generate generic advice. With RAG, the coach's tips are **grounded in specific strategy documents** — binary search theory, difficulty-specific tips, scoring rules. This makes advice more consistent, accurate, and relevant.

### Why a deterministic shortcut for small ranges?

Small LLMs (like gemma-3-1b-it) sometimes misinterpret feedback direction or suggest numbers outside the valid range. When the feedback history logically narrows the answer to 1–2 possibilities, the code computes the answer directly. This hybrid approach combines LLM flexibility for open-ended advice with deterministic reliability for tight ranges.

### Why FAISS instead of a simpler retrieval method?

FAISS provides fast, semantic similarity search. With only 6 documents (chunked into ~15 pieces), a simple keyword search would also work, but FAISS scales if the knowledge base grows and demonstrates a real vector-search implementation.

### Why Gemini + gemma-3-1b-it?

Gemini's embedding model (`gemini-embedding-001`) provides high-quality embeddings on the free tier. The `gemma-3-1b-it` model was chosen for low-cost chat generation. The modular design makes it easy to swap models — just change the `CHAT_MODEL` constant in `rag_engine.py`.

### Trade-offs

- **Small model limitations:** gemma-3-1b-it occasionally gives imprecise advice; the deterministic shortcut and explicit prompt engineering mitigate this.
- **API dependency:** The AI Coach requires a Gemini API key. The game itself works fully offline without it (the coach shows a graceful error message).
- **Knowledge base is static:** Strategy documents are manually authored. In a production system, these could be dynamically updated or crowd-sourced.

---

## Reliability and Evaluation

The AI Coach's reliability is verified through four complementary methods:

1. **Automated tests (15 passing)** — pytest covers game logic (win/loss/hint correctness) and the full RAG pipeline (document loading, chunking, query building, FAISS retrieval, and end-to-end generation with mocked Gemini calls). Tests run without an API key.
2. **Logging** — `rag_engine.py` logs every coaching request: the retrieval query, how many chunks were retrieved with their similarity distances, which knowledge sources were used, and whether the deterministic shortcut fired. Errors are logged with full tracebacks via `logger.exception`.
3. **Error handling** — If the API key is missing or the Gemini API fails, `get_coaching_tip` catches the exception and returns a user-friendly message instead of crashing the app.
4. **Deterministic guardrails** — When feedback narrows the range to 1–2 numbers, the code bypasses the LLM entirely and returns a computed answer. This eliminates the most common failure mode (small LLMs suggesting wrong numbers in tight ranges).

> 15 out of 15 tests passed; the AI Coach struggled with directional feedback on the small model (gemma-3-1b-it), which was resolved by adding explicit prompt rules and a deterministic shortcut for narrow ranges.

---

## Testing Summary

### What's tested (15 tests, all passing)

**Game logic tests** (`test_game_logic.py` — 4 tests):
- Correct win detection when guess equals secret
- "Too High" feedback with "Go LOWER" hint
- "Too Low" feedback with "Go HIGHER" hint
- Regression test: numeric (not lexicographic) comparison for two-digit numbers

**RAG engine tests** (`test_rag_engine.py` — 11 tests):
- Document loading finds all 6 knowledge files with non-empty content
- Text chunking splits long documents and keeps short ones intact
- Query builder produces correct queries for opening, mid-game, and low-attempt states
- FAISS index search returns correct number of results with expected fields
- End-to-end mocked test: verifies the full pipeline (embed → retrieve → generate) returns a valid tip
- Graceful error handling when `GEMINI_API_KEY` is not set

### What worked well

- Mocked API tests let the full RAG pipeline run without an API key, making CI-friendly testing possible.
- The deterministic shortcut for narrow ranges eliminated the most common class of LLM errors.
- Persisting hints and outcome history in `st.session_state` fixed multiple UI bugs where data disappeared across Streamlit reruns.

### What was challenging

- Small LLMs sometimes confused "Too High" (meaning guess too high, go lower) and suggested higher numbers. Solved with explicit prompt rules and pre-computed narrowed ranges.
- Streamlit's rerun model caused UI elements (hints, attempt counters) to show stale data. Solved with `st.empty()` placeholders and session state persistence.

---

## Reflection and Ethics

### What are the limitations or biases in your system?

The AI Coach uses a small model (gemma-3-1b-it) that sometimes misinterprets feedback direction — for example, telling the player to guess higher when the last feedback was "Too High." The knowledge base is limited to six hand-written strategy documents, so the coach can only advise on topics those documents cover. The retrieval step also has an inherent bias toward whichever document chunks happen to be closest in embedding space, which means some strategies may surface more often than others regardless of relevance.

### Could your AI be misused, and how would you prevent that?

The AI Coach is narrowly scoped — it only reads game state and strategy documents, so there is little surface area for misuse. The main risk is prompt injection: a player could type a malicious string as a "guess" that gets embedded into the LLM prompt. This is mitigated by `parse_guess()` rejecting non-integer input before it ever reaches the RAG engine, and by the prompt explicitly instructing the model to only discuss game strategy. The API key is stored in a `.env` file (gitignored) to prevent accidental exposure.

### What surprised you while testing your AI's reliability?

The biggest surprise was how often the small LLM gave *confidently wrong* answers. When the feedback history clearly narrowed the secret number to a range like 14–14, the model still sometimes suggested 12 or 18. This taught me that small models don't reliably follow explicit constraints in prompts, which led to the deterministic shortcut — bypassing the LLM entirely when the range is ≤ 2 numbers. After adding that guardrail, the coach became significantly more trustworthy.

### AI collaboration: one helpful and one flawed suggestion

- **Helpful:** AI (GitHub Copilot) suggested using `st.empty()` as a placeholder to render the attempts counter *after* the submit logic runs, which fixed a bug where the counter showed stale data on every Streamlit rerun. I verified it by clicking Submit and confirming the counter updated immediately.
- **Flawed:** AI initially suggested setting `st.session_state.show_hint = True` directly after the checkbox widget was created. Streamlit raised an API exception because you cannot modify a widget's state after instantiation. I caught this by running the app and seeing the error, then fixed it by moving the reset into the `reset_game()` callback instead.
