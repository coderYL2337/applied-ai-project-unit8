# Common Mistakes in Number Guessing Games

## Mistake 1: Random Guessing

Many players pick numbers at random. This is extremely inefficient. In a 1–100 range, each random guess only has a 1% chance of being correct. Use a systematic strategy like binary search instead.

## Mistake 2: Ignoring Feedback

The game tells you "too high" or "too low" after each guess. Some players don't adjust their next guess based on this feedback. Always use the feedback to narrow your range.

## Mistake 3: Not Splitting the Range Evenly

When narrowing down, some players guess near the edges rather than the middle. Guessing 90 when the range is 1–100 only eliminates 10 numbers if it's "too high," versus 50 numbers if you guess 50. Always split the remaining range in half.

## Mistake 4: Repeating Guesses

Never guess the same number twice — you already know the result. Keep track of your guess history to avoid this.

## Mistake 5: Panicking Near the End

When you're running low on attempts, stay calm and continue using binary search. Panicking and switching to random guessing usually makes things worse. Trust the strategy.

## Mistake 6: Forgetting the Range

Players sometimes guess outside the valid range or forget what range they've narrowed down to. Mentally track your current lower bound and upper bound at all times.
