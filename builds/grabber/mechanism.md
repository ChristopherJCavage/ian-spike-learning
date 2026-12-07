# Mechanism -- Grabber

Pinch. Four wheels, two of them driven, and a claw that does not lift.
Ground is `y = 110`, the floor under the tires. Up is -Y. The front is
+Z, the claw end. Build it with the front pointing away from you, so
left is your left.

## Drive

Each Large Motor turns one rear wheel, straight off its disc. The Large
Motor's disc cannot share one axle with both wheels on a side, so the
front wheel on that side is free. It still has four wheels on the ground.

- Both drive wheels push the same way: it goes straight.
- They push opposite ways: it spins.
- There is no steering wheel and no gears.

The left motor's disc points left. The right motor's disc points right.
An 8M axle through each disc carries the rear wheel. The front axles
pass through the black frame and do not touch a motor.

## Claw

From the front it is a wide upside-down V. Two blue posts stand flat
against the frame. One long light blue bar across them holds two small
Essential motors, side by side, discs forward. Each motor turns one
finger. The motors' lowest point is `y = -11`, about 48 mm off the floor.

Each finger is keyed to its motor. A black axle-pin goes into the
motor's output, and a grey Z28 gear slides onto its axle end, so the
gear turns with the motor. The gear is only a hub; the two gears do not
mesh. The finger's end hole goes on the axle-pin's round end, and a
black peg through its next hole goes into the gear. Two pins on two
lines, so the finger turns with the gear and cannot swivel.

The two motors turn the same amount opposite ways, so the fingers are
mirror images the whole way in. Nothing in between decides which finger
leads. A light blue wheel cup is pinned to the end of each finger, opening
toward the middle. Those two cups are what grip. The inner faces of
the beams used to be the grab; the cups reach in further, and they
meet when the fingers come straight down.

This replaced a crank. Both links of the old claw hung on one pin that
went round in a circle, so the fingers matched only at the start and
the end of a half turn. In between, one finger swung out while the
other swung in, and the middle of the jaws wandered about 13 mm to one
side. The crank was also held to the motor by the friction end of the
axle-pin, so under load it slipped instead of turning.

`PIVOT 18651.dat +Z` is the axle-pin each finger turns on.
`SWEEP 18651.dat +Z -45 0 MIRROR` turns both fingers at once, the right
one the other way, from open to shut, and checks them against the frame
and against each other.

The claw does not lift. A red Essential ball on the floor stops both
fingers at about 16 degrees in. If the ball is off to one side, the
nearer finger rolls it toward the middle until the other finger meets
it, so it ends up centered.

## Face

A black peg in the top front of each small motor, and a round eye tile
on each. The tiles are decorative. `JOINS 98138.dat 61332.dat` is what
holds them in the check. LDraw has no eye print, so the pictures show
blank white discs. The real tiles have the eye.

## Buttons

Left: both wheels forward a short step. Right: the wheels push opposite
ways, a small spin. Center: both claw motors turn in together, then back
to open. Speed stays low so he can walk beside it.
