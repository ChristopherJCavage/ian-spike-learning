# Code -- Grabber

Word Blocks, on the Prime hub. Icon Blocks cannot see four motors.
The hub is bolted to the robot, so the remote is its three buttons.

- Left large motor, port E.
- Right large motor, port F.
- Left small motor, port A. It turns the left finger.
- Right small motor, port B. It turns the right finger.
- Colour sensor, port C. On the top beam, lens forward. It reads a
  colour from about 1 to 2 cm away, and not further.

The claw blocks live in the More Motors extension. Add it from the
puzzle-piece tray at the bottom of the block list first.

Five stacks.

**When the program starts.** Set the relative position of A and B to 0,
and the hub shows a smile. Start the program with the claw open, so
open is 0.

**When the left button is pressed.** Name the two big motors, set the
speed to 30, and start moving forward. It keeps going until the colour
sensor sees red.

**When the right button is pressed.** Same pair, same speed, steering
100 for 8 cm. Steering all the way to one side makes the wheels push
opposite ways, so it turns in place a little.

**When the colour sensor sees red, twice.** Two stacks start together.
One stops the drive motors and closes the left finger, waits, and
opens it. The other closes and opens the right finger. The sign has
to be right in front of the lens. A red ball on the ground is below
the lens, so the sensor is reading the sign, not the ball.

**When the center button is pressed, twice.** Two stacks start on the
same tap. One sends A to relative position 25, waits half a second,
and sends it back to 0. The other does the same for B with -25. The two
fingers turn the same amount opposite ways, until the cups come
straight down and meet. If a ball stops a finger early, going back to 0
still opens it all the way. The screen changes while it grabs.

Each drive stack names the motors itself, so a button still works if
that stack runs first.

If the left button rolls it backward, change forward to backward. If a
finger swings out when it should swing in, change the sign on that
motor's 25. Turn each grey gear by hand first, so you already know
which way closes.

Try it at the table before the kid pages: both fingers have to start
together, and a finger that stops on the ball has to come back open.
