# Binary Search Strategy

The most efficient approach to a number guessing game is the binary search strategy. Always guess the midpoint of the remaining range.

## How It Works

1. Start by guessing the middle of the full range. For a 1–100 range, guess 50.
2. If the answer is "too high," the new range becomes the lower half. Guess the midpoint of that half.
3. If the answer is "too low," the new range becomes the upper half. Guess the midpoint of that half.
4. Repeat until you find the number.

## Why It Works

Each guess eliminates exactly half of the remaining possibilities. With 100 numbers, you need at most 7 guesses (since 2^7 = 128 > 100). This is mathematically optimal.

## Example

- Range: 1–100 → Guess 50 → "Too high"
- Range: 1–49 → Guess 25 → "Too low"
- Range: 26–49 → Guess 37 → "Too low"
- Range: 38–49 → Guess 43 → Correct!

Only 4 guesses needed instead of potentially 100 random tries.
