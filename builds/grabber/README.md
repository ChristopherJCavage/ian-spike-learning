# Build: grabber

category: vehicle
venue: home
hub: prime
kits: 45345, 45678, 45681
skills: motors, tank-steer, claw, buttons, word-blocks
coding: word
age-fit: 6
figma: TBD

Pinch, a little rover with a face and a claw. Two large motors tank-turn
it. Two small Essential motors, up off the floor, each turn one finger,
the same amount opposite ways, so the fingers close together. The three
buttons on the Prime hub are the remote. The claw does not lift.

This is a home build. The Essential hub has two ports, and Pinch needs
four motors, so the brain is the Prime hub. The two large motors are the
same ones the mining drill truck uses, so that truck and Pinch cannot be
built at the same time.

Five story slides come ahead of step 1: the crew finds a red ball, Sully
runs out of claws, Coco shows a pinch, and she says build one.
`story.md` has the slides. They print, so they carry no Back/Next.

Not on the site yet. Drive it on the floor first. A claw that misses the
ball gets fixed in the model before any page goes up.

```
python3 tools/ldrcheck.py check builds/grabber/model.ldr
python3 tools/ldrcheck.py steps builds/grabber/model.ldr
python3 tools/pages.py check builds/grabber
python3 tools/pages.py preview builds/grabber
python3 tools/blocks.py check builds/grabber
python3 tools/blocks.py preview builds/grabber
```
