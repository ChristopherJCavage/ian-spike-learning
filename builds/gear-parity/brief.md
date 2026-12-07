# Brief -- Gear parity

Status: **draft**. Not a build yet. Do this after gear-fractions has been
on the table.

## Idea

Direction, not a new fraction. The blue 20-tooth gear (35185, Expansion,
round hole) sits between two gears and spins free. It flips the
direction and then flips it back, so the ends match.

## Rungs

- One free gear in the middle. The fraction stays. The ends turn the
  same way. Already checked as `tools/fixtures/good-ratio-idler.ldr`:
  12, then 35185, then 12, two studs apart, 1/1 same.
- A chain of three, four, five. He says the direction from whether the
  count of gears is odd or even, before he turns it.
- Close the chain into a ring with an odd count. It jams. Show him why
  with three gears that cannot all mesh, and do not force them.

## Constraints

Prime plus the two blue 35185 gears from the Expansion. No motor.
Answers from `RATIO`. No card until `ldrcheck` is clean.
