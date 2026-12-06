# Math program

Home sessions that push Ian one step past what he can already do. The
work is a machine he builds and turns, not a worksheet. Ian is 6. Where
he is on a ladder is kept in the planning chat, not in this repo.

## How a session runs

1. Open with the last card he solved, cold. If he solves it with no
   help, go to the next card. If he gets stuck, stay on that rung and
   try it another way.
2. See it. Build the machine together from the step pages.
3. He guesses before anyone turns anything.
4. Try it. He turns it, or changes it, to answer the card.
5. He says why, out loud. Pointing at the machine counts. Writing does
   not.
6. Stop at the time you set. Math time does not eat free building.

Some cards hand him somebody's wrong idea (usually Pip's) to test. If a
card stops being fun, go back a rung and come back to it another day.

## What a math build is

`category: math` in `builds/`. No hub and no code. Same pipeline as the
other LEGO builds: `brief.md`, `model.ldr`, a clean `ldrcheck`, LeoCAD
pages and `preview.html`. The cards live in `challenges.md`:

```
card | kind | rung | goal | solution | claim | dial | asks | grown-up
```

Each card is two pages in the preview. The question page takes his guess
by tapping. The answer page comes after it: a clock on the screen he can
wind (the wheel, the arm and the dots on the front, the gears behind the
board), the math, and what you see on the real clock. The guess is shown
next to it, never marked right or wrong.

- `kind` is GUESS, TRY, WHY or STRETCH.
- `asks` is how the guess is taken: `number` (tap 1 to 12), `way` (same
  way or other way), `yesno`, or `say` (say it out loud, then tap).
- `solution` is the model file, or files, the card is checked against,
  or `-` when the card needs no build.
- `claim` is what the checker has to agree with, `;` between several:
  `32270 32498 1/3 reverse` is a `RATIO` line that one of the solutions
  must carry, word for word. `fit 32270 46372` is worked out from the
  tooth counts in `tools/connections.yml`.
- `dial` is the paper clock face (3 or 9 dots), or `-`.
- `grown-up` is the "what you see" text on the answer page: the reason,
  told as what happens on the clock.

`pages.py check` runs `ldrcheck check` on every solution and fails a
card whose claim no solution carries. `pages.py render` draws each
solution. The math sentences and the on-screen clock are both built from
the claim, so neither can say something the model does not.

`python3 tools/ldrcheck.py gears` lists the gears we own and which pairs
fit side by side. Design a card from that list, not from memory.

## Ratio and fractions

Our four side-by-side gear sizes are 12, 20, 28 and 36 teeth: every one
is 4 times an odd number, 8 teeth apart. Neighbours in that list fit on a
straight row of holes. Others don't.

| Pair | Gears | Studs apart | One way | The other way |
|---|---|---|---|---|
| 12 and 20 | 32270, 18575 or 35185 | 2 | 3/5 | 5/3 |
| 20 and 28 | 18575 or 35185, 46372 | 3 | 5/7 | 7/5 |
| 28 and 36 | 46372, 32498 | 4 | 7/9 | 9/7 |
| 12 and 36 | 32270, 32498 | 3 | 1/3 | 3/1 |

35185 is the blue 20-tooth gear with a round hole. It spins free on an
axle. 6589 and 32198 are single bevels; they meet a gear at a right
angle and are not in this table. A pair fits on a straight beam when the
tooth total divides by 16.

The first build, `builds/gear-fractions` (Sully's Slow Clock), puts all
four in one row: Pip 12, Tika 20, Coco 28, Sully 36. Its rungs:

1. `ratio-direction`: which way. Each friend turns opposite to the next.
2. `ratio-count`: count turns. Pip's wheel brings Sully's arm home in 3.
3. `ratio-teeth`: why 3. 12, 24, 36.
4. `ratio-idler`: take the middle friends out. Still 3. They only pass the teeth along, and they have no marker to watch.
5. `ratio-non-unit`: Pip off, wheel on Tika. Home in 9 turns, and the arm went round 5 times.
6. `ratio-fit`: why 12 and 28 can't sit side by side.
7. `ratio-teams` (stretch): in one row the arm can never turn the same way as the wheel. Only a 12 or 28 fits next to a 20 or 36, so the two teams take turns, and 12 to 36 is always an even count.

No card needs anything printed. The homes are two orange round tiles on
pegs, one under the arm and one where the knob points.

Later in this strand, as their own builds: a fraction of a fraction
(`builds/gear-compound`: 1/3 of 1/3), and a gear the size he chooses for
a fraction you name.

## Later strands

Each line is a rung. Briefs only, until that strand's first build.

Parity and direction (`builds/gear-parity`):

- A free 20-tooth gear in the middle flips the direction and leaves the
  fraction alone.
- Odd or even number of gears tells you the direction.
- A closed ring with an odd count jams.

Balance (`builds/balance-beam`):

- Equal arms balance.
- Two weights three holes out balance three weights two holes out.
- Find the missing weight.

Paths (`builds/maze-graphs`):

- A maze drawn as dots and lines.
- A path you can trace without lifting your finger.
- When "keep your right hand on the wall" fails.

Symmetry:

- A build and its mirror.
- How many turns of a turntable bring a shape back.

Counting:

- Every tower from three colours, listed in order.
- The pattern in the totals.

Logic:

- AND and OR, already started in the UFO Case Snap Circuits comic.
- A counter made from flip bricks.
