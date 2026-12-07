# Build: gear-fractions

category: math
venue: home
hub: none
kits: 45345, 45678
skills: gears, fractions, ratio, direction, fraction of a fraction
coding: none
age-fit: 6
figma: TBD
project: gear-fractions
role: main
rungs: ratio-direction, ratio-count, ratio-idler, ratio-non-unit, compound-direction, compound-count, ratio-compound

Sully's Slow Clock. A yellow clock face stands on a white plate, and the
gears live behind it. You wind a green knob on a little azure crank at
the front. Orange dots on the board mark home: where the knob points and
where each hand points. Nothing is printed.

The clock is built three times, one part each (see `parts.md`). Each
part starts from the clock the part before left. Before the build, a
Spark Detectives comic (`comic.md`) teaches the idea: why gears matter,
a worked example, a stop sign he answers out loud, then the crew's
answer. The cards after the build are the problems.

- **Part 1, the mixer, then the small gear and the big gear** (`part-1/`).
  Pip (12 teeth) turns Sully (36) directly, the other way, home in 3.
  Cards 1-2.
- **Part 2, the wind-up duck, then four friends in a row** (`part-2/`).
  Middle gears only pass the teeth. Then the knob moves to the tan
  gear: home in 9. Cards 3-4.
- **Part 3, the kitchen clock, then two hands** (`part-3/`). Stuck gears
  are not a push, so the slow hand goes the same way. 1/3 of 1/3 is
  1/9. Cards 5-7.

No motor and no hub. Essential gives the plate, the green brick, the
white hub, the blue arm, the red 6M axle, the knob, the orange dots and
the frog. Prime gives the yellow board, the gears, the other axles, the
bushes, the pegs and the azure 1x2s. Press G in the preview for the
checker's answer.

```
python3 builds/gear-fractions/comic_art.py
python3 tools/ldrcheck.py check builds/gear-fractions/part-1/model.ldr
python3 tools/ldrcheck.py steps builds/gear-fractions/part-1/model.ldr
python3 tools/pages.py render builds/gear-fractions
python3 tools/pages.py check builds/gear-fractions
python3 tools/pages.py preview builds/gear-fractions
open builds/gear-fractions/preview.html
```

The ladder is `context/math-program.md`.
