# Build: gear-fractions

category: math
venue: home
hub: none
kits: 45345, 45678
skills: gears, fractions, ratio, direction
coding: none
age-fit: 6
figma: TBD
project: gear-fractions
role: main
rungs: ratio-direction, ratio-count, ratio-teeth, ratio-idler, ratio-non-unit, ratio-fit, ratio-teams

Sully's Slow Clock. A yellow clock face stands on a white plate. Four
friends live behind it, four gears in a row: Pip 12 teeth, Tika 20, Coco
28, Sully 36. Wind the green knob on Pip's white wheel at the front, and
Sully's long blue arm goes round the clock, a third of the way each turn,
the other way. Turn the clock round to watch the friends push each other.
Two orange dots on the board mark the homes: one under the arm, one where
the knob points.

No motor and no hub. Essential gives the plate, the green brick, the two
white wheels, the blue arm, the knob, the orange dots and the frog. Prime
gives the yellow board, the gears, the axles, the bushes and the pegs.
Nothing is printed.

Seven cards follow the build, one rung each, from "which way does the
arm go?" to "can you ever make the arm go the same way?". Press G in the
preview for the checker's answer.

```
python3 tools/ldrcheck.py check builds/gear-fractions/model.ldr
python3 tools/ldrcheck.py steps builds/gear-fractions/model.ldr
python3 tools/pages.py render builds/gear-fractions
python3 tools/pages.py check builds/gear-fractions
python3 tools/pages.py preview builds/gear-fractions
open builds/gear-fractions/preview.html
```

The ladder is `context/math-program.md`.
