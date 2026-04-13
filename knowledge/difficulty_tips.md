# Difficulty-Specific Tips

## Easy Mode (1–20, 6 attempts)

The range is small — only 20 numbers. With 6 attempts using binary search, you can always find the number (2^6 = 64 > 20). Start by guessing 10. Even random guessing has decent odds here, but binary search guarantees success.

## Normal Mode (1–100, 8 attempts)

This is the standard challenge. You have 8 attempts for 100 numbers. Binary search needs at most 7 guesses for 100 numbers, so you have a safety margin of one guess. Start with 50 and halve the range each time. Avoid random guessing — the probability of finding it randomly in 8 tries is only 8%.

## Hard Mode (1–50, 5 attempts)

The range (50 numbers) versus attempts (5) is tight. Binary search needs at most 6 guesses for 50 numbers (2^6 = 64 > 50), so you might need some luck. Start at 25, then be precise with your midpoint calculations. Every guess must count — no wasted attempts.

## General Advice Across All Difficulties

- Always start with the midpoint of the range.
- Use each clue ("too high" or "too low") to cut possibilities in half.
- The fewer attempts you have, the more disciplined you must be with binary search.
