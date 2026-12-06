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

## The four friends

Two side-by-side gears mesh when their centres are (T1 + T2) * 1.25 LDU
apart. That is a whole number of studs when T1 + T2 is a multiple of 16.

| Friend | Gear | Teeth | x | To the next one |
|---|---|---|---|---|
| Pip | 32270 | 12 | -120 | 12 + 20 = 32, 2 studs |
| Tika | 18575 | 20 | -80 | 20 + 28 = 48, 3 studs |
| Coco | 46372 | 28 | -20 | 28 + 36 = 64, 4 studs |
| Sully | 32498 | 36 | 60 | |

The holes between them are skip one, skip two, skip three. Every gear sits
at 0 degrees, and at these spacings that is a tooth in a gap for every
pair: `ldrcheck` finds no shared solid.

Behind the board, from the back face out: a bush (z -40..-20), then the
gear (z -60..-40). Tika and Coco have a bush on the front too (z 0..20).

## In front

| Part | Where | z |
|---|---|---|
| Sully's hub, white 43 mm wheel | Sully's axle | 0..35 |
| Two pegs, hub to arm | 20 above and below the axle | 15..55 |
| Sully's arm, blue 7M beam | middle hole over the axle | 35..55 |
| Pip's bushes, three | Pip's yellow axle | 0..60 |
| Pip's wheel, white 43 mm | Pip's yellow axle | 60..95 |
| Knob peg and dark green round brick | 20 below Pip's axle | 75..123 |
| Two dot pegs and orange 2x2 round tiles | board holes 100 below Pip's and Sully's axles | -20..20 |

Each dot is a 2x2 round tile with a hole (15535), pressed on the end of
a black peg: tile z 12..20. The dots sit outside the hubs' reach (54):
their near edge is 80 from the axle. The arm (z 35..55) passes 15 LDU in
front of its dot and lies on it when it hangs down. The crank wheel
starts at z = 60, so nothing that turns can touch either dot. The card
models move the dots with the wheel and the big gear.

Sully's axle is a 4M and ends inside the hub. It does not reach the arm,
so the arm is held by its two pegs and nothing pivots in its holes.

## Clearances

- The arm reaches 109 LDU from Sully's axle. Pip's wheel reaches 54 from
  Pip's. The axles are 180 apart: 16 LDU to spare, and the two are in
  different layers anyway (arm z 35..55, wheel z 60..95).
- The hub reaches 54. Coco's front bush is 80 away and 9 wide: 17 to
  spare.
- The arm starts hanging straight down. Down, it stops at y = -25,
  21 LDU over the studs. Up, it passes the board's top edge by 19 LDU.
- Both homes are at the bottom: the knob points down at its orange dot,
  and the arm hangs down over its own.

## The cards that change the clock

- `challenge-no-middle.ldr`: Tika and Coco out, Sully at x = -60, three
  studs from Pip (12 + 36 = 48). The long arm would reach Pip's axle,
  60 away, so the short azure 1x2 (60483) is the arm: it reaches 29.
- `challenge-tika.ldr`: Pip comes off. The yellow axle, its three
  bushes, the wheel and the knob move to Tika's hole, and Pip's hole is
  left empty. Tika's axle is 140 from Sully's and the wheel reaches 54,
  so the long arm (110) passes behind the wheel's rim: arm front z = 55,
  wheel back z = 60, 5 LDU. The knob (z 75..123) passes in front of the
  wheel, 20 LDU clear of the arm. The model's SWEEP lines turn the arm
  and the crank a full circle: neither touches anything.
- The wheel stays off Coco's hole. Coco is 80 from Sully, so the wheel
  would have to sit out past the arm, and the yellow 7M is not long
  enough to hold the gear behind the board and still reach that wheel.
