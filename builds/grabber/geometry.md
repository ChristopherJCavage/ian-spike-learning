# Geometry -- Grabber

LDraw Y is down. 1 stud is 20 LDU. Ground is `y = 110`. Front is +Z.
`ldrcheck check` is clean on the open pose in `model.ldr`, and its
`SWEEP` closes both fingers together from there.

## Chassis

Large motors at `x = ±40`, `y = 0`, `z = -120`. The left matrix
`0 1 0 -1 0 0 0 0 1` sends the disc out to -X. The right matrix is the
mirror, disc out to +X. The disc hole is only 20 LDU deep, so the drive
axle does not pass through the motor.

Each drive axle is an 8M (`3707`), centered at `x = ±149.5`, so it runs
from the inner end of the disc hole (`x = ±70`) out to the wheel at
`x = ±190`. A red bush at `x = ±100` sits against the disc. Wheel
`49295` is 220 LDU across (88 mm) and 35 LDU thick. Its axle hole is
its own Z, turned onto world X.

The hub sits at `(0, -50, 0)`. Four black pins at `x = ±20` and `±60`,
`y = -50`, `z = -100` pin it to the motor tops. Two more, at
`(±40, -60, 115)`, pin the hub to the front frame.

The frame `64179` is at `(0, -40, 120)`, local Y turned onto +Z, so it
stands up and its thin way is front to back. Front axles are 8M,
centered at `x = ±98`, `y = 0`, `z = 120`, with a yellow half bush at
`x = ±25` and `±55`, one against each side of the frame. Front wheels
at `x = ±165`. The two axles do not meet in the middle.

## Claw

Two blue 7M posts stand at `(±40, 0, 140)`, `z = 130..150`, flat against
the frame's front face. Two black pegs each, at `y = -20` and `y = 20`.

The bar is a light blue 13M at `(0, -40, 160)`, `z = 150..170`. A long
blue peg at `(±40, -40, 160)` runs through the post, the bar, and the
back of a small motor, `z = 130..190`.

The small motors `68488` are at `(±60, -40, 200)`: back face `z = 170`,
output `z = 250`, axle at `(±60, -40)`. A second black peg at
`(±80, -40, 170)` holds each one to the bar. The lowest point is
`y = -11`, about 48 mm off the floor.

Each hub is a black axle-pin `18651` at `(±60, -40, 260)`. Its axle end
runs `z = 230..270`, through the motor's output and the grey Z28 `46372`
at `z = 250..270`, so the gear is keyed to the motor. Its pin end runs
`z = 270..290`. The gears are 73.6 LDU across and 120 apart, so they
clear each other by about 46.

Each finger is a light blue 7M at `z = 270..290`. Its end hole is on the
pin end, at the pivot. Its next hole takes a black peg into the gear's
pin hole 20 LDU out. Two pins on two lines: it turns with the gear and
cannot swivel. The tip hole is 120 LDU from the pivot.

Open, each finger is 25 degrees out from straight down. The tip holes
are at `x = ±110.7`, `y = 68.8`, about 81 mm apart inside.

Each hand is a light blue 3x5 wheel cup, `39370`, pinned to the last
hole of the finger and the hole 40 LDU back, and shifted one beam
forward so it sits against the finger instead of inside it. The cup
opens toward the middle. Its rim reaches about 58 LDU in from the
finger. The program turns 25 degrees, which brings the fingers straight
down. Empty, the cups meet there. A ball stops them sooner, while the
fingers are still a little open, and sits between the two cups.

`SWEEP 18651.dat +Z -25 0 MIRROR` turns both hubs at once through that
25 degrees, the right one the opposite way, and checks the fingers and
the cups against the frame and against each other.

The eye pegs are in the top front hole of each small motor nearer the
middle, at `(±40, -100, 230)`, `z = 210..250`. The tiles sit on their
ends at `z = 250`, above the gears.

## Ball

Essential ball `54821` is 16.5 mm, 41.25 LDU across. On the floor its
center is at `y = 89.4` and its top at `y = 68.8`. The cups reach it while the fingers are still a little open, and the
ball sits between them. If it is off to one side, the nearer cup
reaches it first and rolls it toward the middle until the other cup
meets it.
