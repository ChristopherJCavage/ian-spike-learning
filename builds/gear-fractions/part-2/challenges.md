# Challenges -- Sully's Slow Clock, part 2

After step 11. The cards carry on from part 1's, so they start at 3.

Card 4 moves the crank onto the tan gear: pull the yellow axle out the
front (the small gear and its bush come off the back), pull the tan
gear's black axle out too while holding the tan gear behind the board,
and push the yellow axle through in its place. The small gear, the black
axle and two bushes are left over. The knob's dot moves under the crank.
The grey gear's axle is too short to hold the crank, so no card asks for
it.

solution camera: 20 200

```
card | kind | rung | goal | solution | claim | dial | asks | grown-up
3 | GUESS | ratio-idler | Now there are four gears in a row. Is the arm faster or slower than before? Count the turns until it is back on its dot. | model.ldr | 32270 32498 1/3 reverse | - | number | Still 3, just like with two gears. The tan and grey gears in the middle only pass the 12 teeth along: one turn of the small gear pushes 12 teeth of every gear in the row, and 12 of the big gear's 36 is a third. The middle gears spin, but they do not change how far the big gear goes. Now it is 3 pushes from the knob to the arm, still odd, so the arm still goes the other way.
4 | TRY | ratio-non-unit | Take the small gear off. Move the yellow axle, the crank and the knob to the tan gear's hole. How many turns until the arm is back on its dot? | challenge-tan.ldr | 18575 32498 5/9 same | - | number | The knob is on the 20-tooth gear now. One turn pushes 20 of the big gear's 36 teeth, which is five ninths of a turn, so the arm goes most of the way round and is not home. Nine turns bring it home, and by then the arm has gone round 5 times. Two pushes between the knob and the arm, so they turn the same way.
```
