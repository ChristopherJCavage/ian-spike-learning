# Story -- Pinch Sign

Five slides that come **before step 1**, the way the SPIKE App opens a
project. Chrome and the rules for this track: `context/instruction-screens.md`.

These are **printed on paper**, not clicked through, so they carry no
Back/Next chrome. `preview.html` still pages through them for review, and
its print stylesheet lays the whole deck out one page per sheet.

figma file: TBD

These are not build steps and they are numbered on their own track.
`screens.md` row N renders model step N, so nothing may be inserted ahead
of row 1 -- see the note at the top of `tools/pages.py`.

The cast is our own animal crew, the same four in every story deck (see
`context/instruction-screens.md`): Sully the sloth, Tika the toucan, Pip
the tree frog, and Coco the capybara. They are not minifigures and not
the LEGO Education characters, on purpose. This deck follows the grabber:
the ball is still on the ground until something red says when to close.

```
slide | figma_frame | art | who | copy | camera | overlay
1 | PinchSign/S1-still  | renders/story-01.png | Tika, Pip, Coco, Sully | "The ball was still sitting there." | - | -
2 | PinchSign/S2-write  | renders/story-02.png | Tika | "Tika wrote it down. See red, then grab." | - | -
3 | PinchSign/S3-point  | renders/story-03.png | Pip | "Pip pointed up. A red sign would say when." | - | -
4 | PinchSign/S4-loose  | renders/story-04.png | Tika, Pip, Coco, Sully | "The ball sat in front of the sign. It was not clicked on." | - | -
5 | PinchSign/S5-build  | renders/story-05.png | Coco | "Build the sign. The red face says when to grab." | 18 20 | -
```

Slides 1-4 are drawn with an AI image tool from one character sheet,
`context/story-cast.jpg`, so the four look the same on every page. They
were generated at 16:9 and centre-cropped to 1536x1024, which is one of
the two frame sizes in `context/instruction-screens.md`, so they drop into
a landscape tablet frame with no resampling. Every figure is inside the
crop.

Slide 5 has a `camera`, which means `pages.py render` draws it from
`model.ldr` like any step hero. It is the only slide that is not an
illustration, on purpose.

## Slide 1 -- still there

**Read aloud:** "The ball was still sitting there."

**Why all four:** the opening is the four of them arriving again, seen
from behind, and the ball has not moved.

**Art:** the four on the rainforest path, seen from behind, looking at
the same red ball still on the ground. Soft light. No words.

## Slide 2 -- see red

**Read aloud:** "Tika wrote it down. See red, then grab."

**Why Tika:** she is the one with the notebook. One sentence is the
whole program.

**Art:** Tika on the path, red notebook open, yellow pencil, writing.
The red ball on the ground beside her. No words on the page of the
notebook. No letters anywhere.

## Slide 3 -- the sign

**Read aloud:** "Pip pointed up. A red sign would say when."

**Why Pip:** he is the one who points. The sign in the drawing is a
plain red board on two posts, not the model, so nobody tries to copy
the picture.

**Art:** Pip mid-jump, pointing up at a simple red sign on two plain
posts in the clearing. No ball clicked onto the sign. No words on the
sign.

## Slide 4 -- not clicked on

**Read aloud:** "The ball sat in front of the sign. It was not clicked
on."

**Why all four:** the cheering page, and the rule that the ball stays
loose so the grabber can pick it up.

**Art:** the four together, happy, a simple red sign behind them and
the red ball loose on the ground in front of it. No words.

## Slide 5 -- build it

**Read aloud:** "Coco said: let's build the sign. The red face says
when to grab."

**Why Coco:** she is the builder, the one with the tool belt. She hands
the story over to the bricks.

**Art:** none drawn. `renders/story-05.png` is a LeoCAD shot of the
finished model at camera `18 20`: low enough that the red face and
the loose ball read as one sign. Giving it a camera in the table means
`pages.py render` redraws it whenever the bricks move.

The LeoCAD PNG is transparent and drawn for a white page, so on the
slide's dark background it needs a white plate behind it or the dark
parts disappear. `preview.html` does this automatically for any slide
with a camera; Figma has to do the same.
