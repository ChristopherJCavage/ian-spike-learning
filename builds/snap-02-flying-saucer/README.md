# Build: snap-02-flying-saucer -- The UFO Case

category: circuit
venue: home
hub: none
kits: sc100, scb20
skills: motor, press switch, polarity, thrust, measuring
coding: none
age-fit: 6
project: snap-electricity
role: main
figma: TBD

The Spark Detectives, Module 2. It starts with the UFO (the Jr fan that
flies, then only blows) and continues the next night: the park is dark, so
they light it. Two lights in one line leave the white lamp dark. Two gates
in one line both have to be on. Two gates side by side, either one will do.

**This build needs both boxes.** The saucer is the Jr motor on the 3 V
holder. The park lights are the Beginner 4½ holder, the colour light, the
white lamp, and the glow motor. The side-by-side gates use six blue 3-wires,
so two of them come from the Jr box.

Do Module 1 first (`builds/snap-01-the-loop`).

```bash
python3 tools/snap.py check builds/snap-02-flying-saucer
python3 tools/snap.py render builds/snap-02-flying-saucer
python3 tools/snap.py preview builds/snap-02-flying-saucer    # open preview.html
```

Status: checker green; **not table-tested, and the Jr box is not yet
inventoried**. Which way M1 must spin for the fan to fly (`lift fwd` in
`circuit.snap`) is a guess until Chris runs [`preflight.md`](preflight.md).
