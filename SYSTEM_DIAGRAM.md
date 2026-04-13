# System Architecture Diagram

```mermaid
flowchart TD
    subgraph UI["🎮 Streamlit UI (app.py)"]
        Player["👤 Player"]
        GameUI["Game Interface\n• Difficulty selector\n• Guess input\n• Hint display\n• Score tracker"]
        CoachBtn["'Get Strategy Tip' Button"]
        DebugPanel["Developer Debug Info"]
    end

    subgraph GameLogic["⚙️ Game Logic (logic_utils.py)"]
        ParseGuess["parse_guess()\nValidate input"]
        CheckGuess["check_guess()\nCompare to secret"]
        UpdateScore["update_score()\nCalculate points"]
        GetRange["get_range_for_difficulty()\nSet number range"]
    end

    subgraph RAG["🤖 RAG Engine (rag_engine.py)"]
        NarrowRange["Narrow Range\nCompute valid range\nfrom feedback history"]
        QueryBuilder["build_game_query()\nConvert game state\nto retrieval query"]
        Embedder["Embed Query\n(gemini-embedding-001)"]
        FAISS["FAISS Vector Index\nSimilarity search\n(Top-3 chunks)"]
        LLM["LLM Generation\n(gemma-3-1b-it)\nGenerate coaching tip"]
    end

    subgraph Knowledge["📚 Knowledge Base (knowledge/)"]
        KB1["binary_search_strategy.md"]
        KB2["range_narrowing.md"]
        KB3["difficulty_tips.md"]
        KB4["score_optimization.md"]
        KB5["common_mistakes.md"]
        KB6["game_rules.md"]
    end

    subgraph Testing["🧪 Testing (tests/)"]
        T1["test_game_logic.py\n• Hint direction\n• Win detection\n• Edge cases"]
        T2["test_rag_engine.py\n• Doc loading & chunking\n• Query building\n• FAISS indexing\n• Mocked LLM e2e"]
    end

    Player -->|"enters guess"| GameUI
    GameUI --> ParseGuess
    ParseGuess --> CheckGuess
    CheckGuess -->|"outcome + hint"| GameUI
    CheckGuess --> UpdateScore
    GameUI -->|"difficulty change"| GetRange

    Player -->|"clicks Coach"| CoachBtn
    CoachBtn -->|"game state:\nhistory, outcomes,\ndifficulty, attempts"| NarrowRange
    NarrowRange -->|"range ≤ 2 numbers"| GameUI
    NarrowRange -->|"range > 2"| QueryBuilder
    QueryBuilder --> Embedder
    Embedder --> FAISS

    Knowledge -->|"chunked & embedded\nat startup"| FAISS
    FAISS -->|"top-3 relevant chunks"| LLM
    QueryBuilder -->|"game state context"| LLM
    LLM -->|"coaching tip"| GameUI

    Testing -.->|"validates"| GameLogic
    Testing -.->|"validates"| RAG
```

## Component Summary

| Component | File(s) | Role |
|-----------|---------|------|
| **Streamlit UI** | `app.py` | Player-facing interface: guess input, hints, score, AI Coach button, debug panel |
| **Game Logic** | `logic_utils.py` | Pure functions: parse input, compare guess to secret, compute score, set difficulty range |
| **RAG Engine** | `rag_engine.py` | Retrieval-Augmented Generation pipeline: narrow range from feedback, embed query, retrieve strategy chunks via FAISS, generate coaching tip via LLM |
| **Knowledge Base** | `knowledge/*.md` | 6 strategy documents covering binary search, range narrowing, difficulty tips, score optimization, common mistakes, and game rules |
| **Tests** | `tests/test_game_logic.py`, `tests/test_rag_engine.py` | 15 tests validating game logic correctness and RAG pipeline (document loading, chunking, query building, FAISS search, mocked end-to-end LLM call) |

## Data Flow

1. **Player guesses** → `parse_guess()` validates → `check_guess()` compares to secret → hint + outcome returned to UI
2. **Player clicks "Get Strategy Tip"** → game state (history + outcomes) sent to RAG engine:
   - **Shortcut path:** If feedback narrows range to ≤ 2 numbers, a deterministic tip is returned directly (no LLM call)
   - **RAG path:** Game state → retrieval query → Gemini embedding → FAISS top-3 search → LLM generates coaching tip grounded in retrieved strategy knowledge
3. **Tests** validate both game logic and RAG components independently, using mocked API calls for the LLM
