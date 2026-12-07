# Geometry -- Sully's Slow Clock

LDraw units: 20 LDU is one stud, 0.4 mm is one LDU. +Y is down. The front
is +Z, where Ian sits. From the front, +X is his left. The yellow board's
front face is z = 0. The plate's stud tops are y = -4.

## The board

The 11x19 panel (39369) stands on its long edge. Its bottom row of holes
(panel row x = +100, one every two studs) is at y = -14, the height of
the green 1x16 Technic brick's holes. Four pegs at x = -140, -60, 60 and
140 join them. The panel's bottom edge rests on the plate's studs.

The axle row is panel row x = -20, world y = -134: the fifth row down
from the top. That row has a hole every stud from x = -180 to 180.

## Gears side by side

Two side-by-side gears mesh when their centres are (T1 + T2) * 1.25 LDU
apart. That is a whole number of studs when T1 + T2 is a multiple of 16.

| Gear | Teeth | With | Apart |
|---|---|---|---|
| 32270 | 12 | 36 | 48 teeth, 3 studs |
| 32270 | 12 | 20 | 32 teeth, 2 studs |
| 18575 | 20 | 28 | 48 teeth, 3 studs |
| 46372 | 28 | 36 | 64 teeth, 4 studs |

Every gear sits at 0 degrees, and at these spacings that is a tooth in a
gap for every pair: `ldrcheck` finds no shared solid.

Behind the board, from the back face out: a bush (z -40..-20), then the
gear (z -60..-40). Part 3 adds a second layer, z -80..-60.

## The crank (every part)

| Part | Where | z |
|---|---|---|
| Pip's bushes, three | Pip's yellow 7M | 0..60 |
| The crank, azure 1x2 | end of the yellow 7M, round hole 20 below | 60..80 |
| Knob peg and dark green round brick | the crank's round hole | 60..108 |
| The knob's dot | board hole 100 below Pip's axle | 12..20 |

The crank reaches 40 from Pip's axle with the knob. It sits out at
z 60..80 in every part so the same crank clears the long arm in part 2.

## Part 1: the small gear and the big gear

- Pip (12) at x = -120, Sully (36) at x = -60: 48 teeth, 3 studs.
- The arm is the azure 1x2 keyed on the front of Sully's 4M (z 0..20).
  It reaches 29. The long blue arm reaches 110 and would sweep into the
  crank's axle and bushes 60 away, so it waits for part 2.
- Dots at (-120, -34) and (-60, -34).

## Part 2: four friends in a row

| Friend | Gear | Teeth | x | To the next one |
|---|---|---|---|---|
| Pip | 32270 | 12 | -120 | 12 + 20 = 32, 2 studs |
| Tika | 18575 | 20 | -80 | 20 + 28 = 48, 3 studs |
| Coco | 46372 | 28 | -20 | 28 + 36 = 64, 4 studs |
| Sully | 32498 | 36 | 60 | |

| Part | Where | z |
|---|---|---|
| Sully's hub, white 43 mm wheel | Sully's axle | 0..35 |
| Two pegs, hub to arm | 20 above and below the axle | 15..55 |
| Sully's arm, blue 7M beam | on the two pegs | 35..55 |
| The arm's dot | board hole 100 below Sully's axle | 12..20 |

- The arm reaches 110 from Sully's axle; the crank's reach ends 140
  further off. The hub reaches 54, and Coco's front bush is 80 away and
  9 wide: 17 to spare.
- Sully's axle is a 4M and ends inside the hub, so the arm is held by its
  two pegs and nothing pivots in its holes.
- `challenge-tan.ldr`: Pip comes off, and the yellow axle, its three
  bushes, the crank and the knob move to Tika's hole. Tika is 140 from
  Sully and the crank's reach ends 100 from Sully, so the long arm (110)
  passes behind it: arm front z = 55, crank back z = 60. The knob's dot
  moves to (-80, -34).
- The crank stays off Coco's hole. Coco is 80 from Sully, so the crank
  would have to sit out past the hub and arm, and the yellow 7M is not
  long enough.

## Part 3: two hands

| Axle | x | Behind the board | In front |
|---|---|---|---|
| Pip, yellow 7M | -120 | bush, 12 at z -60..-40 | the crank |
| B, grey 5M (z -79.5..19.5) | -60 | bush, 36 at -60..-40, 12 at -80..-60 | fast hand, azure 1x2, z 0..20 |
| C, red 6M (z -79.5..39.5) | 0 | two bushes, 36 at -80..-60 | bush, slow hand, azure 1x2, z 20..40 |

- Pip's 12 meshes B's 36, and B's 12 meshes C's 36: both pairs 3 studs.
  B's two gears are keyed to one axle, so they turn together.
- 1/3 of 1/3 is 1/9. From the knob: one push to the fast hand (the other
  way), two pushes to the slow hand (the same way). `RATIO 32270.dat#1
  32498.dat#2 1/9 same`; #1 and #2 are file order.
- C's bushes (radius 9) pass B's 36 (tip radius about 47.5) 60 apart:
  about 3.5 LDU. The checker finds no shared solid.
- The hands reach 29 each and sit in different layers, so they never
  meet. Dots at (-60, -34) and (0, -34), with the knob's at (-120, -34).
