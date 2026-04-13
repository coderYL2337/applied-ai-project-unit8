# Range Narrowing Techniques

When playing a number guessing game, the key skill is narrowing down the possible range quickly and systematically.

## Track Your Bounds

After every guess, mentally (or on paper) update the lower and upper bounds of where the secret number can be:
- If you guessed 60 and it's "too high," your new upper bound is 59.
- If you guessed 30 and it's "too low," your new lower bound is 31.

## Avoid Redundant Guesses

Never guess a number outside your current known range. If you know the number is between 30 and 59, guessing 10 or 70 wastes an attempt.

## Use History to Your Advantage

Review your previous guesses and their feedback. Each piece of feedback constrains the answer further. Two guesses like "40 is too low" and "60 is too high" tell you the answer is between 41 and 59.

## Small Range Endgame

When the range narrows to fewer than 5 numbers, you can afford to guess sequentially or pick the middle. You're guaranteed to find it in a few tries.
