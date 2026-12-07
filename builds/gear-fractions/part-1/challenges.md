# Challenges -- Sully's Slow Clock, part 1

After step 14. One card a session is plenty. Start each session with the
last card he solved, cold. If he gets it with no help, go to the next one.

Each card is two pages: the question, which takes his guess by tapping,
then the answer, with a clock on the screen he can wind. The page never
marks the guess right or wrong. He checks it on the real clock.

Every number comes from a `RATIO` line in the solution model.
`pages.py check` fails if a card and its model disagree.

solution camera: 20 200

```
card | kind | rung | goal | solution | claim | dial | asks | grown-up
1 | GUESS | ratio-direction | Turn the knob the way a clock goes. Which way does the arm go? | model.ldr | 32270 32498 1/3 reverse | - | way | Look behind the board. The small gear's teeth push the big gear's teeth, and a pushed gear turns the other way. One push from the knob's gear to the arm's gear, so the arm goes backwards.
2 | GUESS | ratio-count | The knob and the arm are on their orange dots. How many turns of the knob until the arm is back on its dot? | model.ldr | 32270 32498 1/3 reverse | - | number | Each turn walks the arm one third of the way round: 1/3, then 2/3, then 3/3, and 3/3 is all the way home. Put a finger on one tooth of the big gear: one turn of the small gear pushes 12 teeth past it. The big gear has 36, so it takes 12, 24, 36: three turns.
```
