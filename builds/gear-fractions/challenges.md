# Challenges -- Sully's Slow Clock

After step 20. One card a session is plenty. Start each session with the
last card he solved, cold. If he gets it with no help, go to the next one.

Each card is two pages. The question page names no one and takes his
guess by tapping: a number, which way, yes or no, or "I said it out
loud". The answer page comes next: a little clock on the screen he can
wind, the math the checker worked out, and what you see on the real
clock. The page never marks the guess right or wrong. He checks it.

Every number comes from a `RATIO` line in the solution model, or from the
tooth counts for `fit`. `pages.py check` fails if a card and its model
disagree.

Nothing is printed. The two homes are orange dots on the board: one under
the arm, one where the knob points. When a card moves the wheel or the big
gear, its dot moves with it.

Card 4 swaps the long blue arm for the short azure 1x2 piece. The long
arm is 110 LDU and would hit the crank's axle when the wheel sits closer
to the big gear. The wheel never moves onto the grey gear: that hole's
axle is too short to hold the wheel.

solution camera: 20 200

```
card | kind | rung | goal | solution | claim | dial | asks | grown-up
1 | GUESS | ratio-direction | Turn the wheel the way a clock goes. Which way does the arm go? | model.ldr | 32270 32498 1/3 reverse; 32270 46372 3/7 same | - | way | Look behind the board. Each gear pushes the next one the other way. The arm is three pushes from the wheel, so it goes backwards. The grey gear is two pushes away, so it goes the same way as the wheel.
2 | GUESS | ratio-count | The knob and the arm are on their orange dots. How many turns of the wheel until the arm is back on its dot? | model.ldr | 32270 32498 1/3 reverse | - | number | The arm is fixed to the big gear, behind the white hub. Each turn of the small gear walks that big gear one third of the way round, the other way. Three turns and the arm is on its dot again.
3 | WHY | ratio-teeth | The wheel's gear has 12 teeth. The arm's gear has 36. Why is it 3 turns? | model.ldr | 32270 32498 1/3 reverse | - | say | Put a finger on one tooth of the big gear. One turn of the small gear pushes 12 teeth past your finger. The big gear has 36 teeth, so it takes three pushes to come all the way home: 12, then 24, then 36.
4 | TRY | ratio-idler | Take the tan gear and the grey gear off. Put the big gear three holes from the small one. Is the arm faster now? | challenge-no-middle.ldr | 32270 32498 1/3 reverse | - | yesno | The arm still needs 3 turns. The two gears you took off were only passing the 12 teeth along. They never changed how far the big gear turns. Skip two holes: the big gear goes in the third hole from the small one. Use the short azure arm, so it does not hit the wheel, and move the arm's orange dot under it.
5 | TRY | ratio-non-unit | Take the small gear off. Move the yellow axle, the wheel and the knob to the tan gear's hole. How many turns until the arm is back on its dot? | challenge-tika.ldr | 18575 32498 5/9 same | - | number | The wheel is now on the 20-tooth gear. One turn pushes 20 of the big gear's 36 teeth, which is five ninths of a turn, so the arm creeps most of the way round and is not home. Nine turns bring it home, and by then the arm has gone around 5 times. Two pushes between the wheel and the arm means they turn the same way. Move the knob's orange dot under the new wheel.
6 | WHY | ratio-fit | Why can't the 12-tooth gear sit right next to the 28-tooth gear? Take both off and try them on the board. | - | fit 32270 46372; fit 32270 18575 | - | say | Hold them in holes two apart and the teeth jam. Three apart and they do not touch. 12 plus 28 is 40 teeth, and 40 teeth need two and a half studs. The holes are one stud apart, so there is no hole for them. The pairs that do fit are 32 teeth (2 holes), 48 teeth (3 holes) and 64 teeth (4 holes).
7 | STRETCH | ratio-teams | Try to make the arm go the same way as the wheel. Change the middle gears any way you like, but keep them all in the one row. Which way does the arm go? | model.ldr | 32270 32498 1/3 reverse; fit 18575 32498; fit 32270 46372 | - | way | Always the other way. The gears come in two teams: the 12 and the 28 are one team, the 20 and the 36 the other. Only a pair from different teams fits in the row: 12 and 20 is 2 holes, 12 and 36 is 3, 28 and 20 is 3, 28 and 36 is 4. Two from the same team never land on a hole. So the teams take turns along the row, like the colours on the screen. The wheel's gear and the arm's gear are on different teams, so there is always an even number of gears from one to the other, and even means the other way. He can move the big gear along the row too; anywhere closer than where it started, use the short azure arm.
```
