# Story -- Grabber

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
the LEGO Education characters, on purpose. This deck is why Pinch exists:
a red ball on the path, and no claws left to carry it.

```
slide | figma_frame | art | who | copy | camera | overlay
1 | Grabber/S1-ball   | renders/story-01.png | Tika, Pip, Coco, Sully | "Tika, Pip, Coco and Sully found a red ball." | - | -
2 | Grabber/S2-claws  | renders/story-02.png | Sully | "Sully tried to pick it up. He ran out of claws." | - | -
3 | Grabber/S3-pinch  | renders/story-03.png | Coco | "Coco put her paws together. That is a pinch." | - | -
4 | Grabber/S4-home   | renders/story-04.png | Tika, Pip, Coco, Sully | "The ball had to come home with them." | - | -
5 | Grabber/S5-build  | renders/story-05.png | Coco | "Build a grabber. It closes on the ball." | 18 200 | -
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

## Slide 1 -- the ball

**Read aloud:** "Tika, Pip, Coco and Sully found a red ball. It was
sitting on the path."

**Why all four:** the opening slide is the same shape as the other decks,
the four of them arriving somewhere, seen from behind.

**Art:** the four at the edge of a rainforest path, seen from behind,
looking at one red ball on the ground. Soft light. No words.

## Slide 2 -- out of claws

**Read aloud:** "Sully tried to pick the ball up. He ran out of claws."

**Why Sully:** he is the one who notices, and the one whose claws are
not enough. The same joke as the color-counting slide, turned into a
carrying problem.

**Art:** Sully alone on the path, blue beanie, arms up, long claws
spread, the red ball still on the ground. He looks gently stuck, not
sad. No words.

## Slide 3 -- a pinch

**Read aloud:** "Coco put her paws together. That is a pinch."

**Why Coco:** she is the builder. Two paws meeting is the idea of the
claw, drawn as a gesture, not as the model, so nobody tries to copy
the picture.

**Art:** Coco in the clearing, purple tool belt, both paws pressed
together in front of her like a pinch. The red ball on the ground
beside her. No machine, no words.

## Slide 4 -- come home

**Read aloud:** "The ball had to come home with them."

**Why all four:** this is the cheering page. The ball is still loose.
Nobody has clicked it onto anything.

**Art:** the four together on the path, happy, the red ball on the
ground between them, rainforest still thick behind them. No words.

## Slide 5 -- build it

**Read aloud:** "Coco said: let's build a grabber. It closes on the
ball. It does not lift."

**Why Coco:** she is the builder, the one with the tool belt. She hands
the story over to the bricks.

**Art:** none drawn. `renders/story-05.png` is a LeoCAD shot of the
finished model at camera `18 200`: low and nearly head-on, so the eyes,
the sensor, and the two cups read as one grabber. Giving it a camera
in the table means `pages.py render` redraws it whenever the bricks
move.

The LeoCAD PNG is transparent and drawn for a white page, so on the
slide's dark background it needs a white plate behind it or the black
axles disappear. `preview.html` does this automatically for any slide
with a camera; Figma has to do the same.
