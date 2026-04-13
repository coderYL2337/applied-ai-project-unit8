import random
import streamlit as st

from logic_utils import (
    check_guess,
    get_range_for_difficulty,
    parse_guess,
    update_score,
)
from rag_engine import get_coaching_tip

st.set_page_config(page_title="Glitchy Guesser", page_icon="🎮")

st.title("🎮 Game Glitch Investigator")
st.caption("An AI-generated guessing game. Something is off.")

with st.expander("📖 How to Play"):
    st.markdown(
        "1. Pick a **difficulty** in the sidebar (Easy / Normal / Hard).\n"
        "2. Type a whole number and click **Submit Guess**.\n"
        "3. The game tells you if your guess is **too high** or **too low** "
        "(when hints are on).\n"
        "4. Find the secret number before you run out of attempts!\n\n"
        "**Scoring:** Win early for more points (up to 100). "
        "Each extra attempt reduces your bonus. Wrong guesses cost "
        "5 points each.\n\n"
        "💡 Click **Get Strategy Tip** below for AI-powered coaching."
    )

st.sidebar.header("Settings")

difficulty = st.sidebar.selectbox(
    "Difficulty",
    ["Easy", "Normal", "Hard"],
    index=1,
)

attempt_limit_map = {
    "Easy": 6,
    "Normal": 8,
    "Hard": 5,
}
attempt_limit = attempt_limit_map[difficulty]

low, high = get_range_for_difficulty(difficulty)

st.sidebar.caption(f"Range: {low} to {high}")
st.sidebar.caption(f"Attempts allowed: {attempt_limit}")

# Detect difficulty change and reset the game
if "difficulty" not in st.session_state:
    st.session_state.difficulty = difficulty
elif st.session_state.difficulty != difficulty:
    st.session_state.difficulty = difficulty
    st.session_state.secret = random.randint(low, high)
    st.session_state.attempts = 0
    st.session_state.score = 0
    st.session_state.history = []
    st.session_state.outcome_history = []
    st.session_state.status = "playing"
    st.session_state.last_outcome = None
    st.session_state.coaching_tip = None
    st.session_state.hint_message = None

if "secret" not in st.session_state:
    st.session_state.secret = random.randint(low, high)

if "attempts" not in st.session_state:
    st.session_state.attempts = 0

if "score" not in st.session_state:
    st.session_state.score = 0

if "status" not in st.session_state:
    st.session_state.status = "playing"

if "history" not in st.session_state:
    st.session_state.history = []

if "outcome_history" not in st.session_state:
    st.session_state.outcome_history = []

if "show_hint" not in st.session_state:
    st.session_state.show_hint = True

if "last_outcome" not in st.session_state:
    st.session_state.last_outcome = None

if "coaching_tip" not in st.session_state:
    st.session_state.coaching_tip = None

if "hint_message" not in st.session_state:
    st.session_state.hint_message = None

st.subheader("Make a guess")

attempts_info = st.empty()

raw_guess = st.text_input(
    "Enter your guess:",
    key=f"guess_input_{difficulty}"
)

def reset_game():
    st.session_state.attempts = 0
    st.session_state.score = 0
    st.session_state.history = []
    st.session_state.outcome_history = []
    st.session_state.status = "playing"
    st.session_state.show_hint = True
    st.session_state.secret = random.randint(low, high)
    st.session_state.last_outcome = None
    st.session_state.coaching_tip = None
    st.session_state.hint_message = None


col1, col2, col3 = st.columns(3)
with col1:
    submit = st.button("Submit Guess 🚀")
with col2:
    st.button("New Game 🔁", on_click=reset_game)
with col3:
    st.checkbox("Show hint", key="show_hint")

if st.session_state.status != "playing":
    if st.session_state.status == "won":
        st.success("You already won. Start a new game to play again.")
    else:
        st.error("Game over. Start a new game to try again.")
    st.stop()

if submit:
    st.session_state.attempts += 1

    ok, guess_int, err = parse_guess(raw_guess)

    if not ok:
        st.session_state.history.append(raw_guess)
        st.error(err)
    else:
        st.session_state.history.append(guess_int)

        outcome, message = check_guess(guess_int, st.session_state.secret)

        if st.session_state.show_hint:
            st.session_state.hint_message = message
        else:
            st.session_state.hint_message = None

        st.session_state.score = update_score(
            current_score=st.session_state.score,
            outcome=outcome,
            attempt_number=st.session_state.attempts,
        )

        st.session_state.last_outcome = outcome
        st.session_state.outcome_history.append(outcome)

        if outcome == "Win":
            st.balloons()
            st.session_state.status = "won"
            st.success(
                f"You won! The secret was {st.session_state.secret}. "
                f"Final score: {st.session_state.score}"
            )
        else:
            if st.session_state.attempts >= attempt_limit:
                st.session_state.status = "lost"
                st.error(
                    f"Out of attempts! "
                    f"The secret was {st.session_state.secret}. "
                    f"Score: {st.session_state.score}"
                )

if st.session_state.hint_message:
    st.warning(st.session_state.hint_message)

attempts_info.info(
    f"Guess a number between {low} and {high}. "
    f"Attempts used: {st.session_state.attempts}/{attempt_limit}"
)

# ---- AI Coach (RAG) ----
st.divider()
st.subheader("🤖 AI Coach")

if st.button("Get Strategy Tip"):
    with st.spinner("Thinking..."):
        attempts_left = attempt_limit - st.session_state.attempts
        tip = get_coaching_tip(
            difficulty=difficulty,
            history=st.session_state.history,
            attempts_left=attempts_left,
            last_outcome=st.session_state.last_outcome,
            low=low,
            high=high,
            outcome_history=st.session_state.outcome_history,
        )
        st.session_state.coaching_tip = tip

if st.session_state.coaching_tip:
    st.info(st.session_state.coaching_tip)

with st.expander("Developer Debug Info"):
    st.write("Secret:", st.session_state.secret)
    st.write("Attempts used:", st.session_state.attempts)
    st.write("Attempts left:", attempt_limit - st.session_state.attempts)
    st.write("Score:", st.session_state.score)
    st.write("Difficulty:", difficulty)
    st.write("History:", st.session_state.history)

st.divider()
st.caption("Built by an AI that claims this code is production-ready.")
