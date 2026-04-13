# Score Optimization Strategies

## How Scoring Works

In this game, your score depends on when you find the correct answer:
- Winning on an early attempt earns more points (up to 100 points minus a penalty per attempt).
- Each wrong guess costs 5 points, regardless of whether it is too high or too low.

## Maximize Your Score

1. **Win as fast as possible.** Every extra attempt reduces your winning bonus. A first-attempt win gives the highest reward.
2. **Use binary search.** It minimizes the number of guesses needed, directly maximizing your win bonus.
3. **Avoid random guessing.** Random guesses average more attempts, meaning lower scores.

## Minimize Score Loss

- Every wrong guess costs 5 points, so make each guess count.
- Use binary search to minimize the total number of wrong guesses.

## Long-Term Play

If playing multiple rounds, consistent use of binary search will build up a strong cumulative score. One early win can offset several difficult rounds.
