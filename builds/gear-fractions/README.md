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

The clock is built three times, one part each, and each part has its
own lesson and cards (see `parts.md`). Each part starts from the clock
the part before left. After the build, a short comic lesson (Coco and
Tika) works the idea before any card asks him to guess.

- **Part 1, the small gear and the big gear** (`part-1/`). Pip (12 teeth)
  turns Sully (36) directly, and Sully's short azure arm goes a third of
  the way round each turn, the other way. Lesson: push, 12 into 36, home
  in 3. Cards 1-2: which way, and how many turns.
- **Part 2, four friends in a row** (`part-2/`). Tika (20) and Coco (28)
  go between them, and Sully gets the long blue arm at the far end.
  Lesson: middle gears pass teeth along; still 3; then knob on tan.
  Cards 3-4: still 3 turns; knob on the tan gear, 9 turns.
- **Part 3, two hands** (`part-3/`). A second small gear on the big
  gear's axle turns a second big gear. The fast hand goes round once in
  3 turns, the slow hand once in 9, and the slow hand turns the same way
  as the knob. Lesson: stuck gears, even pushes, 1/3 of 1/3. Cards 5-7:
  which way, 9 turns, and why 1/9.

No motor and no hub. Essential gives the plate, the green brick, the
white hub, the blue arm, the red 6M axle, the knob, the orange dots and
the frog. Prime gives the yellow board, the gears, the other axles, the
bushes, the pegs and the azure 1x2s. Press G in the preview for the
checker's answer.

```
python3 tools/ldrcheck.py check builds/gear-fractions/part-1/model.ldr
python3 tools/ldrcheck.py steps builds/gear-fractions/part-1/model.ldr
python3 tools/pages.py render builds/gear-fractions
python3 tools/pages.py check builds/gear-fractions
python3 tools/pages.py preview builds/gear-fractions
open builds/gear-fractions/preview.html
```

The ladder is `context/math-program.md`.
