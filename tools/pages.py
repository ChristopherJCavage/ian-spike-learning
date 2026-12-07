#!/usr/bin/env python3
"""Instruction-page sync and preview for a build folder.

`ldrcheck` proves the model can be built. This proves the *pages* agree
with each other: every `0 STEP` has a `steps.md` block, a `screens.md`
row, and (for build pages) a PNG. It also writes the click-through
HTML Chris can open before anyone spends a Figma frame on a page list
that is still moving.

An optional `story.md` adds the narrative slides that run *ahead* of
step 1, the way the SPIKE App opens a project. They are a separate
track on purpose: `screens.md` row N renders model step N, so a page
inserted ahead of row 1 would silently render the wrong bricks.

An optional `parts.md` makes the build a deck of parts, each its own
folder with its own model, steps and cards, played one after another in
one preview (see `parse_parts`).

An optional `comic.md` is a Spark Detectives chapter per part
(`tools/gearcomic.py`): why it matters, worked examples, a stop sign,
then the reveal. It plays before that part's build. The cards after
the build are the problems.

    python3 tools/pages.py check builds/mining-drill-truck
    python3 tools/pages.py preview builds/mining-drill-truck
    python3 tools/pages.py pdf builds/mining-drill-truck
    python3 tools/pages.py render builds/mining-drill-truck
"""

from __future__ import annotations

import argparse
import html
import json
import math
import os
import re
import signal
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

import gearcomic

REPO = Path(__file__).resolve().parent.parent
LEOCAD = Path("/Applications/LeoCAD.app/Contents/MacOS/LeoCAD")


def _find_chrome() -> Path:
    """Mac app bundle first (Chris's machine), then common Linux binaries."""
    mac = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    if mac.is_file():
        return mac
    for name in ("google-chrome-stable", "google-chrome", "chromium-browser", "chromium"):
        found = shutil_which(name)
        if found:
            return Path(found)
    return mac


def shutil_which(cmd: str) -> str | None:
    from shutil import which

    return which(cmd)


CHROME = _find_chrome()
VIEWPOINTS = {"front", "back", "left", "right", "top", "bottom", "home"}

# Render recipe. The job of a step page is to answer one question for a
# six-year-old: which piece is new and where does it go?
#
# FADE_COLOR ghosts everything already built, so the new part is the only
# saturated thing on the page and needs no false colour to stand out --
# it keeps its real colour, which is also the colour the child has to find
# in the bin. Lower alpha means more ghosted. HIGHLIGHT_COLOR only applies
# to steps that ask for it in `screens.md`, for a pale part that would
# otherwise disappear into the ghost.
RENDER_W, RENDER_H = 3000, 2250
FADE_COLOR = "#60FFFFFF"
HIGHLIGHT_COLOR = "#FFFF00FF"
LINE_WIDTH = "2"
AA_SAMPLES = "8"

# LeoCAD frames every step against the whole model's extent, so step 1 of
# the chameleon lands at 11% of the canvas and prints as a speck. Each
# render is trimmed to its own content and padded back out to one hero
# size, so the subject fills the page and every page is the same shape.
HERO_W, HERO_H = 2000, 1500
HERO_MARGIN = 0.05

STEP_HEAD = re.compile(r"^Step\s+(\d+)\s+--\s+(.*)$")
FIELD = re.compile(r"^\s+(Sub|Bin|Remove|Add|Do|Check|Note):\s*(.*)$")


@dataclass
class Step:
    number: int
    title: str
    sub: str = ""
    bin: str = ""
    # What comes off before this page's parts go on: the first page of a
    # part that rebuilds the one before it.
    remove: list[str] = field(default_factory=list)
    add: list[str] = field(default_factory=list)
    do: str = ""
    check: str = ""
    note: str = ""


@dataclass
class Screen:
    number: int
    figma_frame: str
    png: str
    parts_added: str
    camera: str
    highlight: str
    copy: str

    @property
    def has_png(self) -> bool:
        return self.png.startswith("renders/") and self.png.endswith(".png")


@dataclass
class Slide:
    number: int
    figma_frame: str
    art: str
    who: str
    copy: str
    camera: str = ""
    overlay: str = ""

    @property
    def has_art(self) -> bool:
        return self.art.startswith("renders/") and self.art.endswith(".png")

    @property
    def has_overlay(self) -> bool:
        return self.overlay.startswith("renders/") and self.overlay.endswith(".png")

    @property
    def is_render(self) -> bool:
        """A slide with a camera is a LeoCAD shot of the finished model,
        refreshed by `pages.py render` like any step hero. Without one it
        is drawn art that lives in git."""
        return bool(self.camera.strip())


def parse_steps(path: Path) -> list[Step]:
    if not path.is_file():
        sys.exit(f"missing {path}")
    steps: list[Step] = []
    current: Step | None = None
    field_name: str | None = None
    buf: list[str] = []

    def flush_field() -> None:
        nonlocal field_name, buf
        if current is None or field_name is None:
            buf = []
            return
        text = " ".join(s.strip() for s in buf if s.strip())
        if field_name == "Add":
            current.add = [s.strip() for s in buf if s.strip()]
        elif field_name == "Remove":
            current.remove = [s.strip() for s in buf if s.strip()]
        elif field_name == "Sub":
            current.sub = text
        elif field_name == "Bin":
            current.bin = text
        elif field_name == "Do":
            current.do = text
        elif field_name == "Check":
            current.check = text
        elif field_name == "Note":
            current.note = text
        field_name = None
        buf = []

    for line in path.read_text().splitlines():
        head = STEP_HEAD.match(line)
        if head:
            flush_field()
            if current is not None:
                steps.append(current)
            current = Step(number=int(head.group(1)), title=head.group(2).strip())
            continue
        tagged = FIELD.match(line)
        if tagged and current is not None:
            flush_field()
            field_name = tagged.group(1)
            buf = [tagged.group(2)]
            continue
        if current is not None and field_name is not None and (
            line.startswith("      ") or line.startswith("\t")
        ):
            buf.append(line)
    flush_field()
    if current is not None:
        steps.append(current)
    return steps


def parse_screens(path: Path) -> list[Screen]:
    if not path.is_file():
        sys.exit(f"missing {path}")
    rows: list[Screen] = []
    in_fence = False
    for line in path.read_text().splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence or "|" not in line:
            continue
        if line.lower().lstrip().startswith("step"):
            continue
        cells = [c.strip() for c in line.split("|")]
        cells = [c for c in cells if c != ""]
        if len(cells) < 4 or not cells[0].isdigit():
            continue
        # Legacy: step | figma | png | parts | copy
        # Current: step | figma | png | parts | camera | highlight | copy
        if len(cells) >= 7:
            copy = cells[6]
            camera = cells[4]
            highlight = cells[5]
        else:
            copy = cells[4] if len(cells) > 4 else ""
            camera = "55 225"
            highlight = "yes"
        copy = copy.strip().strip('"')
        rows.append(
            Screen(
                number=int(cells[0]),
                figma_frame=cells[1],
                png=cells[2],
                parts_added=cells[3],
                camera=camera,
                highlight=highlight.lower(),
                copy=copy,
            )
        )
    return rows


@dataclass
class Part:
    number: int
    folder: str
    title: str


ROMAN = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI"}


def parse_parts(path: Path) -> list[Part]:
    """A build told in parts, one folder each, played in order.

    part | folder | title

    Each folder is a build on its own -- model.ldr, steps.md, screens.md,
    challenges.md, renders/ -- so `check` and `render` run on it as they
    would on any build. The parent keeps story.md and the one preview.
    A later part starts from the model the part before it left: its first
    step page says what comes off (`Remove:` in steps.md).
    """
    if not path.is_file():
        return []
    rows: list[Part] = []
    in_fence = False
    for line in path.read_text().splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence or "|" not in line:
            continue
        if line.lower().lstrip().startswith("part"):
            continue
        cells = [c.strip() for c in line.split("|")]
        cells = [c for c in cells if c != ""]
        if len(cells) < 3 or not cells[0].isdigit():
            continue
        rows.append(Part(int(cells[0]), cells[1], cells[2].strip().strip('"')))
    return rows


@dataclass
class LessonPage:
    number: int
    who: str
    title: str
    copy: str
    diagram: str


CAST_FILES = {
    "sully": "cast-sully.png",
    "tika": "cast-tika.png",
    "pip": "cast-pip.png",
    "coco": "cast-coco.png",
}

LESSON_DIAGRAMS = {
    "push",
    "thirds",
    "home",
    "pass",
    "still3",
    "tan9",
    "stuck",
    "sameway",
    "ninth",
}


def parse_lesson(path: Path) -> list[LessonPage]:
    """Worked-example pages before the cards.

    page | who | title | copy | diagram
    """
    if not path.is_file():
        return []
    rows: list[LessonPage] = []
    in_fence = False
    for line in path.read_text().splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence or "|" not in line:
            continue
        if line.lower().lstrip().startswith("page"):
            continue
        cells = [c.strip() for c in line.split("|")]
        cells = [c for c in cells if c != ""]
        if len(cells) < 5 or not cells[0].isdigit():
            continue
        rows.append(
            LessonPage(
                number=int(cells[0]),
                who=cells[1].strip(),
                title=cells[2].strip().strip('"'),
                copy=cells[3].strip().strip('"'),
                diagram=cells[4].strip().lower(),
            )
        )
    return rows


def _deck_root(build: Path) -> Path:
    """A part folder's parent when that parent has `parts.md`, else `build`."""
    parent = build.parent
    if (parent / "parts.md").is_file():
        return parent
    return build


def parse_story(path: Path) -> list[Slide]:
    """Narrative slides that play before step 1. Optional: a build with
    no `story.md` goes straight to bricks, which is how every build here
    worked before the chameleon."""
    if not path.is_file():
        return []
    rows: list[Slide] = []
    in_fence = False
    for line in path.read_text().splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence or "|" not in line:
            continue
        if line.lower().lstrip().startswith("slide"):
            continue
        cells = [c.strip() for c in line.split("|")]
        cells = [c for c in cells if c != ""]
        if len(cells) < 5 or not cells[0].isdigit():
            continue
        rows.append(
            Slide(
                number=int(cells[0]),
                figma_frame=cells[1],
                art=cells[2],
                who=cells[3],
                copy=cells[4].strip().strip('"'),
                camera=cells[5] if len(cells) > 5 and cells[5] != "-" else "",
                overlay=cells[6] if len(cells) > 6 and cells[6] != "-" else "",
            )
        )
    return rows


sys.path.insert(0, str(REPO / "tools"))
import ldrcheck  # noqa: E402  tooth counts live in connections.yml, read through it

CARD_KINDS = ("GUESS", "TRY", "WHY", "STRETCH")
CARD_PROMPT = {
    "GUESS": "Guess first. Then turn it and see.",
    "TRY": "Build it. Guess before you turn it.",
    "WHY": "Say why. Show it on the clock.",
    "STRETCH": "Only if he is still having fun.",
}
# How the question page takes his guess. The answer page never grades it:
# it shows the guess next to the clock turning, and he checks himself.
CARD_ASKS = ("number", "way", "yesno", "say")
CLAIM_RATIO = re.compile(
    r"(\S+)\s+(\S+)\s+(\d+)/(\d+)\s+(same|reverse)", re.IGNORECASE
)
CLAIM_FIT = re.compile(r"fit\s+(\S+)\s+(\S+)", re.IGNORECASE)
SOLUTION_CAMERA = re.compile(r"^solution camera:\s*(.+)$", re.IGNORECASE | re.MULTILINE)


def _gear_ref(token: str) -> str:
    """`32270` and `32270.dat#2` name the same kind of thing as RATIO does."""
    name, _, index = token.strip().lower().partition("#")
    name = name if name.endswith(".dat") else f"{name}.dat"
    return f"{name}#{index}" if index else name


def _gear_part(ref: str) -> str:
    return ref.partition("#")[0]


@dataclass
class Claim:
    kind: str  # "ratio" or "fit"
    driver: str
    driven: str
    num: int = 0
    den: int = 0
    way: str = ""

    def key(self) -> tuple:
        return (self.kind, self.driver, self.driven, self.num, self.den, self.way)


def parse_claim(text: str) -> Claim | None:
    text = text.strip()
    fit = CLAIM_FIT.fullmatch(text)
    if fit:
        return Claim("fit", _gear_ref(fit.group(1)), _gear_ref(fit.group(2)))
    ratio = CLAIM_RATIO.fullmatch(text)
    if not ratio:
        return None
    num, den = int(ratio.group(3)), int(ratio.group(4))
    if num == 0 or den == 0:
        return None
    g = math.gcd(num, den)
    return Claim(
        "ratio",
        _gear_ref(ratio.group(1)),
        _gear_ref(ratio.group(2)),
        num // g,
        den // g,
        ratio.group(5).lower(),
    )


@dataclass
class Challenge:
    number: int
    kind: str
    rung: str
    goal: str
    solutions: list[str]
    claim_text: str
    claims: list[Claim | None]
    dial: int
    grownup: str
    asks: str = "say"


def parse_challenges(path: Path) -> list[Challenge]:
    """Try-it cards after the last step. Optional, like story.md.

    card | kind | rung | goal | solution | claim | dial | asks | grown-up

    `asks` is how the question page takes the guess: `number`, `way`,
    `yesno` or `say`. An older eight-column table has no `asks` and gets
    `say`. The grown-up column is the "what you see" text on the answer
    page.

    `solution` is one or more model files, or `-` for a card that needs no
    build. `claim` is one or more of `driver driven p/q same|reverse` (a
    RATIO line the solution has to carry) or `fit a b` (worked out from the
    tooth counts), separated by `;`.
    """
    if not path.is_file():
        return []
    rows: list[Challenge] = []
    in_fence = False
    for line in path.read_text().splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence or "|" not in line:
            continue
        if line.lower().lstrip().startswith("card"):
            continue
        cells = [c.strip() for c in line.split("|")]
        cells = [c for c in cells if c != ""]
        if len(cells) < 6 or not cells[0].isdigit():
            continue
        dial = cells[6] if len(cells) > 6 else "-"
        solutions = [] if cells[4] == "-" else cells[4].split()
        if len(cells) > 8:
            asks, grownup = cells[7].lower(), cells[8]
        else:
            asks, grownup = "say", cells[7] if len(cells) > 7 else ""
        rows.append(
            Challenge(
                number=int(cells[0]),
                kind=cells[1].upper(),
                rung=cells[2],
                goal=cells[3].strip().strip('"'),
                solutions=solutions,
                claim_text=cells[5],
                claims=[parse_claim(c) for c in cells[5].split(";")],
                dial=int(dial) if dial.isdigit() else 0,
                grownup=grownup.strip().strip('"'),
                asks=asks,
            )
        )
    return rows


def _ratio_lines(path: Path) -> list[Claim]:
    found = []
    for line in path.read_text().splitlines():
        fields = line.split()
        if len(fields) < 7 or fields[0] != "0" or fields[1].upper() != "!LDRCHECK":
            continue
        if fields[2].upper() != "RATIO":
            continue
        claim = parse_claim(" ".join(fields[3:7]))
        if claim:
            found.append(claim)
    return found


def _turns(n: int) -> str:
    return "1 time" if n == 1 else f"{n} times"


def _how_far(num: int, den: int) -> str:
    if num < den:
        return f"{num}/{den} of the way around"
    whole, part = divmod(num, den)
    if not part:
        return f"around {_turns(whole)}"
    return f"around {whole} and {part}/{den} times"


def claim_sentences(
    claim: Claim, dial: int = 0, names: tuple[str | None, str | None] = (None, None)
) -> list[str]:
    """What the checker worked out, said the way a grown-up would say it.
    `names` are what the pages call the two gears ("knob", "slow hand")
    when the card's machine knows; otherwise their tooth counts."""
    ta = ldrcheck.part_teeth(_gear_part(claim.driver))
    tb = ldrcheck.part_teeth(_gear_part(claim.driven))
    a = names[0] or (f"{ta}-tooth gear" if ta else _gear_part(claim.driver))
    b = names[1] or (f"{tb}-tooth gear" if tb else _gear_part(claim.driven))
    if claim.kind == "fit":
        total = (ta or 0) + (tb or 0)
        studs = total / 16
        studs_text = f"{studs:g}" if studs != int(studs) + 0.5 else f"{int(studs)} and a half"
        fits = total % 16 == 0
        return [
            f"{ta} + {tb} = {total} teeth. Every 16 teeth is one stud, so "
            f"the two axles have to be {studs_text} studs apart.",
            "The board has a hole every stud, so they fit."
            if fits
            else "The board has a hole every stud, so there is no hole "
            "for them. They miss, or they jam.",
        ]
    way = "the other way" if claim.way == "reverse" else "the same way"
    out = [
        f"One turn of the {a} turns the {b} "
        f"{_how_far(claim.num, claim.den)}, {way}."
    ]
    if claim.num == 1 and 1 < claim.den <= 4:
        out.append(
            "Turn by turn: "
            + ", ".join(f"{k}/{claim.den}" for k in range(1, claim.den + 1))
            + f". {claim.den}/{claim.den} is all the way round: home."
        )
    if claim.den > 1:
        out.append(
            f"After {claim.den} turns of the {a}, both are home. "
            f"The {b} went {_how_far(claim.num, 1)}."
        )
    if dial:
        if (claim.num * dial) % claim.den:
            out.append(f"On the {dial}-dot face it stops between dots.")
        else:
            step = (claim.num * dial // claim.den) % dial
            spots = dial // math.gcd(dial, step) if step else 1
            jump = "1 dot" if step == 1 else f"{step} dots"
            out.append(
                f"On the {dial}-dot face it jumps {jump} each turn and "
                f"lands on {spots} of the {dial} dots before it is back on "
                f"the star."
            )
    return out


DIAL_COLORS = (
    "#e63946", "#f4a261", "#e9c46a", "#57cc99", "#2a9d8f",
    "#4ea8de", "#5e60ce", "#c77dff", "#f28ab2",
)


def dial_svg(divisions: int) -> str:
    """A printable clock face, true size: 76 mm across, home at the bottom.

    A ring of coloured slices with a dot on each one. On a face that splits
    into thirds the dots at the thirds are big. The middle is left white
    for the hub, with a cross where the axle goes through. The dots sit
    near the inside of the ring, so a neighbour's bush can come through
    the paper further out without landing on a dot.
    """
    r_out, r_in, r_dot = 38.0, 22.5, 28.5
    big_every = divisions // 3 if divisions % 3 == 0 and divisions > 3 else 1
    parts = []
    # Home is the bottom: the arm hangs down at the star, the same way the
    # crank's knob points down at its gem.
    home = math.pi / 2
    for i in range(divisions):
        a0 = home + (i - 0.5) * 2 * math.pi / divisions
        a1 = home + (i + 0.5) * 2 * math.pi / divisions
        large = 1 if a1 - a0 > math.pi else 0
        pts = [
            (r_out * math.cos(a0), r_out * math.sin(a0)),
            (r_out * math.cos(a1), r_out * math.sin(a1)),
            (r_in * math.cos(a1), r_in * math.sin(a1)),
            (r_in * math.cos(a0), r_in * math.sin(a0)),
        ]
        color = DIAL_COLORS[i % len(DIAL_COLORS)]
        parts.append(
            f'<path d="M {pts[0][0]:.2f} {pts[0][1]:.2f} '
            f'A {r_out} {r_out} 0 {large} 1 {pts[1][0]:.2f} {pts[1][1]:.2f} '
            f'L {pts[2][0]:.2f} {pts[2][1]:.2f} '
            f'A {r_in} {r_in} 0 {large} 0 {pts[3][0]:.2f} {pts[3][1]:.2f} Z" '
            f'fill="{color}" stroke="#ffffff" stroke-width="0.6"/>'
        )
    for i in range(divisions):
        ang = home + i * 2 * math.pi / divisions
        x, y = r_dot * math.cos(ang), r_dot * math.sin(ang)
        big = i % big_every == 0
        if i == 0:
            star = []
            for k in range(10):
                rr = 4.6 if k % 2 == 0 else 2.0
                aa = -math.pi / 2 + k * math.pi / 5
                star.append(f"{x + rr * math.cos(aa):.2f},{y + rr * math.sin(aa):.2f}")
            parts.append(
                f'<polygon points="{" ".join(star)}" fill="#ffffff" '
                f'stroke="#222222" stroke-width="0.6"/>'
            )
        else:
            rad = 3.4 if big else 2.2
            parts.append(
                f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{rad}" fill="#ffffff" '
                f'stroke="#222222" stroke-width="0.6"/>'
            )
    parts.append(
        f'<circle cx="0" cy="0" r="{r_out}" fill="none" stroke="#222222" stroke-width="0.5"/>'
    )
    parts.append('<line x1="-2" y1="0" x2="2" y2="0" stroke="#222222" stroke-width="0.4"/>')
    parts.append('<line x1="0" y1="-2" x2="0" y2="2" stroke="#222222" stroke-width="0.4"/>')
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg" width="80mm" height="80mm" '
        'viewBox="-40 -40 80 80">\n' + "\n".join(parts) + "\n</svg>\n"
    )


def card_dials(cards: list[Challenge]) -> list[int]:
    return sorted({c.dial for c in cards if c.dial})


def write_dials(build: Path, cards: list[Challenge]) -> None:
    folder = build / "renders"
    folder.mkdir(exist_ok=True)
    for n in card_dials(cards):
        (folder / f"dial-{n}.svg").write_text(dial_svg(n))


def solution_png(name: str) -> str:
    return f"renders/solution-{Path(name).stem}.png"


def card_solutions(cards: list[Challenge]) -> list[str]:
    seen: dict[str, None] = {}
    for card in cards:
        for name in card.solutions:
            seen.setdefault(name, None)
    return list(seen)


def check_challenges(build: Path, problems: list[str], first: int = 1) -> list[Challenge]:
    """`first` is the number this file's first card must carry: in a build
    told in parts the cards are numbered straight through the deck."""
    cards = parse_challenges(build / "challenges.md")
    if not cards:
        return cards
    _contiguous([c.number for c in cards], "challenges.md", problems, first)
    checker = REPO / "tools" / "ldrcheck.py"
    verdict: dict[str, list[str] | None] = {}
    for name in card_solutions(cards):
        path = build / name
        if not path.is_file():
            verdict[name] = None
            continue
        result = subprocess.run(
            [sys.executable, str(checker), "check", str(path)],
            capture_output=True,
            text=True,
        )
        verdict[name] = (
            []
            if result.returncode == 0
            else [
                ln.strip()
                for ln in (result.stdout + result.stderr).splitlines()
                if "FAIL" in ln or ln.strip().endswith("problem(s)")
            ]
        )
    for card in cards:
        where = f"card {card.number}"
        if card.kind not in CARD_KINDS:
            problems.append(f"{where}: kind must be one of {', '.join(CARD_KINDS)}")
        if card.asks not in CARD_ASKS:
            problems.append(f"{where}: asks must be one of {', '.join(CARD_ASKS)}")
        if not card.grownup:
            problems.append(f"{where}: no grown-up line")
        carried: list[Claim] = []
        for name in card.solutions:
            if verdict.get(name) is None:
                problems.append(f"{where}: missing {name}")
                continue
            if verdict[name]:
                problems.append(
                    f"{where}: {name} does not check clean ({'; '.join(verdict[name][:3])})"
                )
            carried.extend(_ratio_lines(build / name))
        keys = {c.key() for c in carried}
        for text, claim in zip(card.claim_text.split(";"), card.claims):
            if claim is None:
                problems.append(
                    f"{where}: claim {text.strip()!r} is neither "
                    f"'driver driven p/q same|reverse' nor 'fit a b'"
                )
                continue
            if claim.kind == "fit":
                for ref in (claim.driver, claim.driven):
                    part = _gear_part(ref)
                    if not ldrcheck.part_teeth(part):
                        problems.append(f"{where}: {part} has no tooth count")
                    elif ldrcheck.part_mesh(part) != "parallel":
                        problems.append(f"{where}: {part} is not a side-by-side gear")
                continue
            if not card.solutions:
                problems.append(f"{where}: a ratio claim needs a solution model")
            elif claim.key() not in keys:
                problems.append(
                    f"{where}: no solution carries RATIO {claim.driver} "
                    f"{claim.driven} {claim.num}/{claim.den} {claim.way}"
                )
        if card.dial:
            dial = build / "renders" / f"dial-{card.dial}.svg"
            if not dial.is_file():
                problems.append(f"{where}: no renders/dial-{card.dial}.svg (run preview)")
            elif dial.read_text() != dial_svg(card.dial):
                problems.append(f"{where}: renders/dial-{card.dial}.svg is stale (run preview)")
    gears = {gear_png(part) for part in all_gear_parts(build, cards)}
    for png in sorted(gears):
        if not (build / png).is_file():
            problems.append(f"missing {png} (run render)")
    on_disk_gears = {f"renders/{p.name}" for p in (build / "renders").glob("gear-*.png")}
    for extra in sorted(on_disk_gears - gears):
        problems.append(f"renders/ has an unlisted gear picture: {extra}")
    wanted = {solution_png(name) for name in card_solutions(cards)}
    for png in sorted(wanted):
        if not (build / png).is_file():
            problems.append(f"missing {png} (run render)")
    on_disk = {f"renders/{p.name}" for p in (build / "renders").glob("solution-*.png")}
    for extra in sorted(on_disk - wanted):
        problems.append(f"renders/ has an unlisted solution picture: {extra}")
    return cards


def count_ldr_steps(path: Path) -> tuple[int, int]:
    """Return (0 STEP count, max part-step). Part-step 1 is before the
    first `0 STEP`; each `0 STEP` increments. A trailing STEP after the
    last brick is the empty coding page and does not raise max part-step."""
    step = 1
    max_part = 0
    n_step_meta = 0
    for line in path.read_text().splitlines():
        fields = line.split()
        if not fields:
            continue
        if fields[0] == "0" and len(fields) >= 2 and fields[1].upper() == "STEP":
            step += 1
            n_step_meta += 1
            continue
        if fields[0] == "1":
            max_part = max(max_part, step)
    return n_step_meta, max_part


def _contiguous(nums: list[int], label: str, problems: list[str], first: int = 1) -> None:
    if not nums:
        problems.append(f"{label}: none found")
        return
    expect = list(range(first, first + len(nums)))
    if nums != expect:
        problems.append(f"{label}: expected {expect}, got {nums}")


def check_story(build: Path, problems: list[str]) -> list[Slide]:
    slides = parse_story(build / "story.md")
    on_disk = sorted((build / "renders").glob("story-*.png"))
    if not slides:
        # A comic.md build retired the old story slides. Leftover
        # renders/story-*.png are the previous openers, not a broken deck.
        if on_disk and not (build / "comic.md").is_file():
            problems.append(
                f"renders/ has story art but no story.md: "
                f"{[p.name for p in on_disk]}"
            )
        return slides
    _contiguous([s.number for s in slides], "story.md", problems)
    named: set[str] = set()
    for sl in slides:
        if not sl.has_art:
            problems.append(
                f"slide {sl.number}: art must be renders/*.png, got {sl.art}"
            )
            continue
        named.add(sl.art)
        if sl.is_render and not sl.art.startswith("renders/story-"):
            # `render` would overwrite whatever this points at, and the
            # check views are wanted at their own cameras.
            problems.append(
                f"slide {sl.number}: a slide with a camera is rendered, so "
                f"its art must be renders/story-NN.png, not {sl.art}"
            )
        if not (build / sl.art).is_file():
            problems.append(f"missing {sl.art}")
        if sl.overlay:
            if not sl.has_overlay:
                problems.append(
                    f"slide {sl.number}: overlay must be renders/*.png, "
                    f"got {sl.overlay}"
                )
            else:
                named.add(sl.overlay)
                if not (build / sl.overlay).is_file():
                    problems.append(f"missing {sl.overlay}")
    orphans = sorted({f"renders/{p.name}" for p in on_disk} - named)
    if orphans:
        problems.append(f"renders/ has unlisted story art: {orphans}")
    return slides


def check_deck(build: Path, parts: list[Part]) -> int:
    """A build in parts: the story at the top, then each part checked as
    the build it is, with its cards numbered on from the part before."""
    problems: list[str] = []
    slides = check_story(build, problems)
    comic = gearcomic.parse_comic(build / "comic.md")
    if (build / "comic.md").is_file():
        problems.extend(gearcomic.check_comic(build, comic, [p.number for p in parts]))
    _contiguous([p.number for p in parts], "parts.md", problems)
    first = 1
    cards = 0
    lesson_n = 0
    for part in parts:
        folder = build / part.folder
        if not (folder / "model.ldr").is_file():
            problems.append(f"part {part.number}: no {part.folder}/model.ldr")
            continue
        if check_build(folder, first_card=first):
            problems.append(f"part {part.number} ({part.folder}) has problems, above")
        n = len(parse_challenges(folder / "challenges.md"))
        lesson_n += len(parse_lesson(folder / "lesson.md"))
        first += n
        cards += n
        print()
    print(f"{build}")
    if comic.chapters:
        nslides = sum(len(c.slides) for c in comic.chapters)
        print(f"  comic.md     {len(comic.chapters)} chapters, {nslides} slides")
    elif slides:
        print(f"  story.md     {len(slides)} slides before part 1")
    lesson_bit = f", {lesson_n} lesson pages" if lesson_n else ""
    print(f"  parts.md     {len(parts)} parts{lesson_bit}, {cards} cards")
    if problems:
        print(f"\n{len(problems)} problem(s)")
        for p in problems:
            print(f"  {p}")
        return 1
    print("\n0 problem(s)")
    return 0


def check_build(build: Path, first_card: int = 1) -> int:
    steps = parse_steps(build / "steps.md")
    screens = parse_screens(build / "screens.md")
    ldr = build / "model.ldr"
    if not ldr.is_file():
        sys.exit(f"missing {ldr}")
    n_meta, max_part = count_ldr_steps(ldr)
    renders = sorted((build / "renders").glob("step-*.png"))
    render_nums = []
    for png in renders:
        m = re.match(r"step-(\d+)\.png$", png.name)
        if m:
            render_nums.append(int(m.group(1)))

    problems: list[str] = []
    slides = check_story(build, problems)
    lessons = check_lesson(build, problems)
    _contiguous([s.number for s in steps], "steps.md", problems)
    _contiguous([s.number for s in screens], "screens.md", problems)
    if len(steps) != len(screens):
        problems.append(
            f"steps.md has {len(steps)} blocks, screens.md has {len(screens)} rows"
        )
    else:
        for st, sc in zip(steps, screens):
            if st.number != sc.number:
                problems.append(
                    f"step {st.number} in steps.md vs screen {sc.number}"
                )

    png_screens = [s for s in screens if s.has_png]
    if max_part != len(png_screens):
        problems.append(
            f"model has parts through step {max_part}, "
            f"screens.md names {len(png_screens)} PNGs"
        )
    if n_meta != max_part:
        # Trailing 0 STEP after the last brick is required: it closes
        # the last build page. Coding-only trailing STEP would make
        # n_meta == max_part + 1; we accept that too.
        if n_meta != max_part + 1:
            problems.append(
                f"model has {n_meta} `0 STEP` lines and parts through step "
                f"{max_part} (want equal, or one extra empty coding STEP)"
            )

    named = []
    for sc in png_screens:
        m = re.search(r"step-(\d+)\.png$", sc.png)
        if not m:
            problems.append(f"screen {sc.number}: cannot parse PNG name {sc.png}")
            continue
        n = int(m.group(1))
        named.append(n)
        if n != sc.number:
            problems.append(
                f"screen {sc.number} points at {sc.png} (number mismatch)"
            )
        png_path = build / sc.png
        if not png_path.is_file():
            problems.append(f"missing {sc.png}")
    if sorted(named) != sorted(render_nums):
        extra = sorted(set(render_nums) - set(named))
        missing = sorted(set(named) - set(render_nums))
        if extra:
            problems.append(f"renders/ has unlisted step PNGs: {extra}")
        if missing:
            problems.append(f"screens.md names PNGs not on disk: {missing}")

    cards = check_challenges(build, problems, first_card)

    print(f"{build}")
    if slides:
        print(f"  story.md     {len(slides)} slides before step 1")
    print(f"  steps.md     {len(steps)} blocks")
    print(f"  screens.md   {len(screens)} rows")
    print(f"  model.ldr    {n_meta} STEP, parts through {max_part}")
    print(f"  renders/     {len(renders)} step PNGs")
    if lessons:
        print(f"  lesson.md    {len(lessons)} pages before the cards")
    if cards:
        print(f"  challenges.md  {len(cards)} cards")
    if problems:
        print(f"\n{len(problems)} problem(s)")
        for p in problems:
            print(f"  {p}")
        return 1
    print("\n0 problem(s)")
    return 0


def _esc(s: str) -> str:
    return html.escape(s, quote=True)


LESSON_CSS = """
  /* Worked-example lesson pages between Meet the gears and the cards. */
  .lesson { background: #fffdf6; }
  .card-kind.lesson-badge { background: #8a6d1f; min-width: 120px; }
  .lesson-body { flex: 1 1 auto; min-height: 0; display: grid;
    grid-template-columns: minmax(0, 0.9fr) minmax(0, 1.3fr); gap: 24px;
    align-items: stretch; margin-top: 8px; }
  .lesson-who { background: #fff8e8; border-radius: 18px; padding: 16px 18px;
    display: flex; flex-direction: column; align-items: center; gap: 10px;
    min-height: 0; overflow: auto; }
  .lesson-cast { width: min(42%, 160px); aspect-ratio: 1; object-fit: cover;
    border-radius: 50%; background: #fff; border: 4px solid #e6cf8f; }
  .lesson-cast.missing { display: flex; align-items: center; justify-content: center;
    font-weight: 800; color: #8a6d1f; }
  .lesson-name { margin: 0; font-size: 22px; font-weight: 800; color: #8a6d1f; }
  .lesson-copy { margin: 0; font-size: clamp(16px, 2.4vh, 22px); line-height: 1.35;
    text-align: center; }
  .lesson-art { min-width: 0; min-height: 0; display: flex; align-items: center;
    justify-content: center; background: #fbfaf5; border-radius: 18px; padding: 12px; }
  .lesson-svg { width: 100%; height: 100%; max-height: 100%; }
  @media (max-width: 900px) {
    .lesson-body { grid-template-columns: minmax(0, 1fr); }
    .lesson-who { max-height: 34%; flex-direction: row; flex-wrap: wrap;
      justify-content: center; }
    .lesson-cast { width: 72px; }
  }
  @media print {
    .lesson { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  }
"""


CARD_CSS = '\n  /* Challenge cards: a question page, then an answer page. */\n  .challenge header h1 { font-size: clamp(20px, 3.2vh, 34px); }\n  .challenge header h1.small { font-size: clamp(16px, 2.4vh, 24px); color: #444; }\n  .kind-guess .card-kind { background: #5e60ce; }\n  .kind-try .card-kind { background: #f08a3c; }\n  .kind-why .card-kind { background: #2a9d8f; }\n  .kind-stretch .card-kind { background: #e5679f; }\n  .card-kind.answer-badge { background: #e63946; }\n  .qmark { font-size: 60px; font-weight: 900; color: #f4a261; line-height: 1;\n    animation: bob 1.6s ease-in-out infinite; }\n  @keyframes bob { 0%, 100% { transform: translateY(0) rotate(-8deg); }\n    50% { transform: translateY(-10px) rotate(8deg); } }\n  .qbody { flex: 1 1 auto; min-height: 0; display: grid;\n    grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr); gap: 28px; align-items: center; }\n  .qart { min-height: 0; height: 100%; display: flex; flex-direction: column;\n    align-items: center; justify-content: center; gap: 12px; }\n  .qart > .qpic { flex: 1 1 auto; min-height: 0; }\n  .gear-strip { flex: none; display: flex; gap: 14px; justify-content: center; flex-wrap: wrap; }\n  .gear-card { margin: 0; display: flex; flex-direction: column; align-items: center;\n    background: #fbfaf5; border-radius: 16px; padding: 8px 12px 6px; }\n  .gear-card { justify-content: flex-end; }\n  .gear-card img { height: calc(min(22vh, 170px) * var(--s, 1)); width: auto; }\n  .gear-card figcaption { font-size: 20px; text-align: center; }\n  .gear-role { display: block; font-size: 15px; font-weight: 800; color: #5e60ce;\n    text-transform: uppercase; letter-spacing: .06em; }\n  .gear-card figcaption b { font-size: 34px; color: #e63946; }\n  .gear-card.big { padding: 14px 18px 10px; }\n  .gear-card.big img { height: calc(min(40vh, 280px) * var(--s, 1)); width: auto; }\n  .gear-card.big figcaption { font-size: 26px; }\n  .gear-card.big figcaption b { font-size: 48px; }\n  .gear-missing { width: 96px; height: 72px; display: flex; align-items: center; justify-content: center;\n    font-size: 28px; font-weight: 800; background: #eee; border-radius: 50%; }\n  .meet-row { flex: 1 1 auto; min-height: 0; display: flex; gap: 18px; align-items: center;\n    justify-content: center; flex-wrap: wrap; }\n  .meet-note { flex: none; text-align: center; font-size: 22px; margin: 8px 0; }\n  .card-kind.meet-badge { background: #2a9d8f; }\n  .qpic { max-width: 100%; max-height: 100%; object-fit: contain; }\n  .qpic.dial { width: min(100%, 44vh); height: auto; }\n  .wiggle { animation: wiggle 3.2s ease-in-out infinite; }\n  @keyframes wiggle { 0%, 100% { transform: rotate(-4deg); } 50% { transform: rotate(4deg); } }\n  .guess { background: #f4f1ff; border-radius: 22px; padding: 20px 22px; }\n  .guess-title { font-size: 28px; font-weight: 800; margin: 0 0 14px; }\n  .chips { display: flex; flex-wrap: wrap; gap: 12px; }\n  .chip { --chip: #5e60ce; border: 4px solid var(--chip); background: #fff; color: #111;\n    font: 800 26px/1 "Helvetica Neue", Helvetica, Arial, sans-serif; min-width: 60px; height: 60px;\n    border-radius: 30px; cursor: pointer; transition: transform .15s; }\n  .chip:hover { transform: scale(1.08); }\n  .chip.picked { background: var(--chip); color: #fff; transform: scale(1.15); animation: pop .35s; }\n  @keyframes pop { 0% { transform: scale(.8); } 60% { transform: scale(1.3); } 100% { transform: scale(1.15); } }\n  .chips.big .chip { height: 88px; border-radius: 22px; padding: 0 24px; display: flex;\n    align-items: center; gap: 12px; font-size: 26px; }\n  .chip svg { width: 46px; height: 46px; pointer-events: none; }\n  .chip span { pointer-events: none; }\n  .chip.way { --chip: #4ea8de; } .chip.yes { --chip: #2a9d8f; } .chip.no { --chip: #e63946; }\n  .chip.said { --chip: #f08a3c; padding: 0 22px; border-radius: 22px; }\n  .say-bubble { display: flex; flex-direction: column; gap: 14px; align-items: flex-start;\n    font-size: 24px; font-weight: 700; }\n  .say-bubble > span { background: #fff; border: 3px solid #f08a3c; border-radius: 22px;\n    padding: 14px 20px; position: relative; }\n  .guess-said { min-height: 1.4em; font-size: 22px; font-weight: 800; color: #5e60ce; margin: 14px 0 0; }\n  .your-guess { margin: 6px 0 0; font-size: 20px; font-weight: 800; color: #5e60ce; min-height: 1.2em; }\n  .abody { flex: 1 1 auto; min-height: 0; display: grid;\n    grid-template-columns: minmax(0, 1.6fr) minmax(0, 1fr); gap: 20px; margin-top: 6px; }\n  .play { min-height: 0; display: flex; flex-direction: column; gap: 10px; }\n  .toys { flex: 1 1 auto; min-height: 0; display: flex; gap: 12px; }\n  .toy { flex: 1 1 0; min-width: 0; min-height: 0; display: flex; flex-direction: column;\n    align-items: center; justify-content: center; background: #fbfaf5; border-radius: 18px; padding: 8px; }\n  .toy-stack { flex: 1 1 0; min-width: 0; min-height: 0; display: flex; flex-direction: column; gap: 12px; }\n  .toys:has(.toy-stack) > .toy[data-kind="machine"] { flex-grow: 1.8; }\n  .toy img.shot { max-width: 100%; max-height: 100%; object-fit: contain; width: auto; }\n  .toy-svg { flex: 1 1 auto; min-height: 0; width: 100%; height: 100%; }\n  .toy-caption { font-size: 17px; font-weight: 700; margin: 2px 0; text-align: center; }\n  .toy-count { font-size: 18px; text-align: center; min-height: 1.3em; }\n  .toy-verdict { font-size: 24px; font-weight: 900; min-height: 1.3em; }\n  .toy-verdict.jam { color: #e63946; } .toy-verdict.miss { color: #4ea8de; } .toy-verdict.fit { color: #2a9d8f; }\n  .toy-controls, .fit-controls { display: flex; flex-wrap: wrap; gap: 10px; align-items: center;\n    justify-content: center; }\n  .go { font: 700 18px "Helvetica Neue", Helvetica, Arial, sans-serif; padding: 12px 18px;\n    border: 0; border-radius: 14px; cursor: pointer; color: #fff; background: #2a9d8f; }\n  .go.home { background: #5e60ce; } .go.reset { background: #8d8d8d; } .go.fitpick { background: #f08a3c; }\n  .go.fitpick.on { outline: 4px solid #222; }\n  .go:disabled { opacity: .45; cursor: default; }\n  .turns { font-size: 22px; margin-left: 6px; }\n  .turn-arrow { opacity: 0; transition: opacity .5s; }\n  .moved .turn-arrow { opacity: 1; }\n  .explain { min-height: 0; overflow: auto; background: #fff8e8; border-radius: 18px; padding: 14px 18px; }\n  .explain h2 { font-size: 15px; text-transform: uppercase; letter-spacing: .07em; color: #8a6d1f; margin: 8px 0 4px; }\n  .explain ul { padding-left: 20px; margin: 4px 0 10px; }\n  .explain li, .explain p { margin: 4px 0; font-size: 16px; line-height: 1.4; }\n  .toy-svg circle, .toy-svg polygon { transform-box: fill-box; transform-origin: center; }\n  .lit { animation: pop .45s; }\n  .star { transform-box: fill-box; transform-origin: center; }\n  .star.home { animation: starspin 1s ease-out; }\n  @keyframes starspin { 0% { transform: scale(1) rotate(0); } 45% { transform: scale(2) rotate(200deg); }\n    100% { transform: scale(1) rotate(360deg); } }\n  .jam { animation: shake .4s; }\n  @keyframes shake { 0%, 100% { transform: translateX(0); } 25% { transform: translateX(-5px); }\n    75% { transform: translateX(5px); } }\n  .confetti { position: fixed; width: 11px; height: 11px; border-radius: 3px; pointer-events: none;\n    z-index: 10; animation: fly 1.2s ease-out forwards; }\n  @keyframes fly { to { transform: translate(var(--dx), var(--dy)) rotate(600deg); opacity: 0; } }\n  @media (max-width: 900px) {\n    .qbody, .abody { grid-template-columns: minmax(0, 1fr); }\n  }\n  @media print {\n    .toy-controls, .fit-controls { display: none !important; }\n    .qmark, .wiggle { animation: none !important; }\n  }\n'

TOY_JS = '\nconst SVGNS = \'http://www.w3.org/2000/svg\';\nconst DOT_COLORS = [\'#e63946\', \'#f4a261\', \'#e9c46a\', \'#57cc99\', \'#2a9d8f\', \'#4ea8de\', \'#5e60ce\', \'#c77dff\', \'#f28ab2\'];\nconst GEAR_FILL = { 12: \'#2b2b2b\', 20: \'#d4a76a\', 28: \'#a3a8ad\', 36: \'#2b2b2b\' };\nconst K = 1.6;  // drawing pixels per tooth of pitch radius (1.25 LDU per tooth)\n\nfunction mk(tag, attrs, parent) {\n  const e = document.createElementNS(SVGNS, tag);\n  for (const k in attrs) e.setAttribute(k, attrs[k]);\n  if (parent) parent.appendChild(e);\n  return e;\n}\nfunction at(r, deg) {  // clockwise from the top\n  const a = deg * Math.PI / 180;\n  return [r * Math.sin(a), -r * Math.cos(a)];\n}\nfunction gearPath(teeth, r) {\n  const ro = r + 2 * K, ri = r - 2.4 * K, step = 360 / teeth;\n  let out = \'\';\n  for (let i = 0; i < teeth; i++) {\n    const c = i * step;\n    for (const [rr, dd] of [[ri, -0.32], [ro, -0.14], [ro, 0.14], [ri, 0.32]]) {\n      const [x, y] = at(rr, c + dd * step);\n      out += (out ? \'L\' : \'M\') + x.toFixed(2) + \',\' + y.toFixed(2);\n    }\n  }\n  return out + \'Z\';\n}\nfunction drawGear(svg, cx, cy, teeth, opts) {\n  const r = teeth * K;\n  const g = mk(\'g\', { transform: `translate(${cx} ${cy})`, class: opts.cls || \'\' }, svg);\n  const spin = mk(\'g\', {}, g);\n  const teethG = mk(\'g\', {}, spin);\n  mk(\'path\', { d: gearPath(teeth, r), fill: opts.fill || GEAR_FILL[teeth] || \'#666\',\n    stroke: \'#111\', \'stroke-width\': 1 }, teethG);\n  mk(\'circle\', { r: r * 0.62, fill: \'none\', stroke: \'rgba(255,255,255,.28)\', \'stroke-width\': 2 }, teethG);\n  // The red marker sits at the bottom, in the spinning group but not the\n  // tooth-phase group, so it lines up exactly with the knob (small gear) and\n  // the arm (big gear): both start pointing down at their homes.\n  const [mx, my] = at(r - 2.4 * K - 4, 180);\n  mk(\'circle\', { cx: mx, cy: my, r: Math.max(3, r * 0.08), fill: \'#e63946\' }, spin);\n  if (opts.label !== false) {\n    const t = mk(\'text\', { x: 0, y: Math.max(5, r * 0.15), \'text-anchor\': \'middle\',\n      \'font-size\': Math.max(12, r * 0.42), \'font-weight\': 800,\n      fill: teeth === 20 ? \'#3b2a12\' : \'#fff\', \'font-family\': \'Helvetica, Arial, sans-serif\' }, g);\n    t.textContent = teeth;\n  }\n  return { g, spin, teeth: teethG, r };\n}\nconst SAME = \'#2a9d8f\', OTHER = \'#9b5de5\';\nconst HOME = \'#fe8a18\';  // the orange round tiles on the real board\nfunction turnArrow(parent, cx, cy, r, cw, color) {\n  // An arc over the top of a part, its head pointing the way the part turns.\n  const a0 = cw ? -35 : 35, a1 = -a0;\n  const [x0, y0] = at(r, a0), [x1, y1] = at(r, a1);\n  const g = mk(\'g\', { class: \'turn-arrow\', transform: `translate(${cx} ${cy})` }, parent);\n  mk(\'path\', { d: `M${x0},${y0} A${r},${r} 0 0 ${cw ? 1 : 0} ${x1},${y1}`, fill: \'none\',\n    stroke: color, \'stroke-width\': 4, \'stroke-linecap\': \'round\' }, g);\n  const t = a1 * Math.PI / 180, s = cw ? 1 : -1;\n  const tx = s * Math.cos(t), ty = s * Math.sin(t), nx = Math.sin(t), ny = -Math.cos(t);\n  const pts = [[x1 + tx * 9, y1 + ty * 9], [x1 + nx * 7, y1 + ny * 7], [x1 - nx * 7, y1 - ny * 7]];\n  mk(\'polygon\', { points: pts.map(p => p.map(v => v.toFixed(2)).join(\',\')).join(\' \'), fill: color }, g);\n  return g;\n}\nfunction phase(teeth, contactDeg, toothThere) {\n  const step = 360 / teeth;\n  const base = ((contactDeg % step) + step) % step;\n  return toothThere ? base : base - step / 2;\n}\nfunction fracText(n, d) {\n  const g = (a, b) => b ? g(b, a % b) : a;\n  const k = g(n, d);\n  return `${n / k}/${d / k}`;\n}\nfunction roundsText(turns, num, den, who) {\n  who = who || \'The arm\';\n  const whole = Math.floor(turns * num / den), rem = (turns * num) % den;\n  if (!rem) return whole === 1 ? `${who} went round <b>1</b> time.` : `${who} went round <b>${whole}</b> times.`;\n  if (!whole) return `${who} went <b>${fracText(rem, den)}</b> of the way round.`;\n  return `${who} went round <b>${whole}</b> and <b>${fracText(rem, den)}</b> times.`;\n}\n\nfunction buildRatio(box) {\n  const a = +box.dataset.a, b = +box.dataset.b, num = +box.dataset.num, den = +box.dataset.den;\n  const same = box.dataset.way === \'same\', dots = +box.dataset.dots || den;\n  // Top row is the front of the clock: the wheel and its knob, the red gem,\n  // and the clock face with the arm. Bottom row is behind the board, drawn\n  // as if you could see through it, so every part turns the way it does\n  // from the front.\n  const R = 62, hub = 24, wr = 34, pad = 16, gap = 46;\n  const ra = a * K, rb = b * K, ti = 16, ri = ti * K;\n  const frontW = pad + 2 * wr + gap + 2 * R + pad;\n  const backW = pad + 2 * ra + (same ? 2 * ri : 0) + 2 * rb + pad;\n  const W = Math.max(frontW, backW) + 8;\n  const yF = 18 + R + 6, yB = yF + R + 34 + Math.max(rb, ra) + 4;\n  const H = yB + Math.max(rb, ra) + 14;\n  box.innerHTML = \'\';\n  const svg = mk(\'svg\', { viewBox: `0 0 ${W} ${H}`, class: \'toy-svg\', role: \'img\',\n    \'aria-label\': `${a} teeth turning ${b} teeth` }, box);\n  const label = (x, y, text) => {\n    const t = mk(\'text\', { x, y, \'font-size\': 8, \'font-weight\': 700, fill: \'#8a6d1f\',\n      \'font-family\': \'Helvetica, Arial, sans-serif\', \'letter-spacing\': \'0.06em\' }, svg);\n    t.textContent = text;\n  };\n  label(pad, 14, \'THE FRONT\');\n  label(pad, yF + R + 26, \'BEHIND THE BOARD\');\n\n  const xw = (W - frontW) / 2 + pad + wr, xd = xw + wr + gap + R;\n  mk(\'circle\', { cx: xd, cy: yF, r: R, fill: \'#fff6dc\', stroke: \'#e6cf8f\', \'stroke-width\': 3 }, svg);\n  const dotEls = [];\n  for (let k = 0; k < dots; k++) {\n    const [x, y] = at(R - 11, 180 + k * 360 / dots);\n    if (k === 0) {\n      dotEls.push(mk(\'circle\', { cx: xd + x, cy: yF + y, r: 9, fill: HOME,\n        stroke: \'#7a3b0c\', \'stroke-width\': 1.3, class: \'star\' }, svg));\n    } else {\n      dotEls.push(mk(\'circle\', { cx: xd + x, cy: yF + y, r: dots > 5 ? 5.5 : 7, fill: \'#fff\',\n        stroke: \'#222\', \'stroke-width\': 1.3 }, svg));\n    }\n  }\n  const arm = mk(\'g\', { transform: `translate(${xd} ${yF})` }, svg);\n  const armSpin = mk(\'g\', {}, arm);\n  mk(\'circle\', { r: hub, fill: \'#ffffff\', stroke: \'#b9b9b9\', \'stroke-width\': 2 }, armSpin);\n  mk(\'rect\', { x: -6, y: -18, width: 12, height: R - 6 + 18, rx: 6, fill: \'#1e66d0\',\n    stroke: \'#0b3a80\', \'stroke-width\': 1.2 }, armSpin);\n  mk(\'circle\', { cx: 0, cy: R - 8, r: 7, fill: \'#ffffff\', stroke: \'#0b3a80\', \'stroke-width\': 1.6 }, armSpin);\n\n  const wheel = mk(\'g\', { transform: `translate(${xw} ${yF})` }, svg);\n  const wheelSpin = mk(\'g\', {}, wheel);\n  mk(\'circle\', { r: wr, fill: \'#ffffff\', stroke: \'#9c9c9c\', \'stroke-width\': 3 }, wheelSpin);\n  mk(\'circle\', { r: wr - 9, fill: \'none\', stroke: \'#dddddd\', \'stroke-width\': 2 }, wheelSpin);\n  mk(\'circle\', { cx: 0, cy: 18, r: 10, fill: \'#1f7a43\', stroke: \'#0d3b1f\', \'stroke-width\': 1.6 }, wheelSpin);\n  mk(\'circle\', { r: 4, fill: \'#f2c94c\' }, wheelSpin);\n  const gy = yF + wr + 16;\n  mk(\'circle\', { cx: xw, cy: gy, r: 9, fill: HOME, stroke: \'#7a3b0c\', \'stroke-width\': 1.3 }, svg);\n\n  const x0 = (W - backW) / 2 + pad;\n  const xa = x0 + ra, xi = same ? xa + ra + ri : 0, xb = (same ? xi + ri : xa + ra) + rb;\n  const drv = drawGear(svg, xa, yB, a, {});\n  const idl = same ? drawGear(svg, xi, yB, ti, { fill: \'#d7dbe0\', label: false }) : null;\n  const drn = drawGear(svg, xb, yB, b, {});\n\n  const cap = document.createElement(\'div\');\n  cap.className = \'toy-caption\';\n  cap.innerHTML = `The ${a}-tooth gear turns the ${b}-tooth gear` + (same ? \', with a helper gear in between\' : \'\') + \'.\';\n  const count = document.createElement(\'div\');\n  count.className = \'toy-count\';\n  box.append(cap, count);\n\n  const pa = phase(a, 90, true);\n  let pi = 0, pb;\n  if (same) {\n    pi = phase(ti, 270, false);\n    const step = 360 / ti, rightIsTooth = Math.abs((((90 - pi) % step) + step) % step) < 0.01;\n    pb = phase(b, 270, !rightIsTooth);\n  } else {\n    pb = phase(b, 270, false);\n  }\n  drv.teeth.setAttribute(\'transform\', `rotate(${pa})`);\n  if (idl) idl.teeth.setAttribute(\'transform\', `rotate(${pi})`);\n  drn.teeth.setAttribute(\'transform\', `rotate(${pb})`);\n  const armAt = (turns) => turns * 360 * (a / b) * (same ? 1 : -1);\n  const toy = {\n    den,\n    pose(turns) {\n      wheelSpin.setAttribute(\'transform\', `rotate(${turns * 360})`);\n      drv.spin.setAttribute(\'transform\', `rotate(${turns * 360})`);\n      if (idl) idl.spin.setAttribute(\'transform\', `rotate(${-turns * 360 * a / ti})`);\n      drn.spin.setAttribute(\'transform\', `rotate(${armAt(turns)})`);\n      armSpin.setAttribute(\'transform\', `rotate(${armAt(turns)})`);\n    },\n    land(turns) {\n      count.innerHTML = roundsText(turns, num, den) + ` <span style="color:#777">(${a * turns} teeth pushed)</span>`;\n      const deg = ((armAt(turns) % 360) + 360) % 360, step = 360 / dots;\n      const k = Math.round(deg / step) % dots;\n      if (Math.abs(deg - Math.round(deg / step) * step) > 0.5) return false;\n      const dot = dotEls[k];\n      if (k === 0) {\n        if (turns > 0) {\n          dot.classList.remove(\'home\'); void dot.getBBox(); dot.classList.add(\'home\');\n          return dot;\n        }\n        return false;\n      }\n      dot.setAttribute(\'fill\', DOT_COLORS[k % DOT_COLORS.length]);\n      dot.classList.remove(\'lit\'); void dot.getBBox(); dot.classList.add(\'lit\');\n      return false;\n    },\n    reset() {\n      dotEls.forEach((d, k) => { if (k) d.setAttribute(\'fill\', \'#fff\'); d.classList.remove(\'lit\', \'home\'); });\n      toy.pose(0);\n      count.innerHTML = \'Turn the wheel and watch the arm.\';\n    },\n  };\n  toy.reset();\n  return toy;\n}\n\n\nfunction turnsText(turns, num, den) {\n  const tot = turns * num, whole = Math.floor(tot / den), rem = tot % den;\n  if (!tot) return \'0\';\n  if (!rem) return whole === 1 ? \'1 turn\' : `${whole} turns`;\n  if (!whole) return `${fracText(rem, den)} turn`;\n  return `${whole} and ${fracText(rem, den)} turns`;\n}\n\nfunction buildMachine(box) {\n  // The real gear train from the solution model, seen from the front: the\n  // front row is the wheel and a clock face per hand where they really\n  // sit; behind the board is every gear, drawn as if you could see through\n  // it. Gears stacked on one axle sit in a second row, joined to their\n  // partner by a dashed axle. How far each gear turns comes from the checker.\n  // A "which way" card draws arrows instead of turn counts, and its faces\n  // have only the home dot: thirds or "1/3 turn" would answer the next card.\n  const data = JSON.parse(box.dataset.machine);\n  const gears = data.gears, way = box.dataset.mode === \'way\';\n  const dotsAttr = +box.dataset.dots || 0;\n  const s = K / 1.25;\n  const wheelG = gears.find(g => g.wheel);\n  const hands = gears.filter(g => g.arm).sort((a, b) => a.arm - b.arm);\n  const sx = (g) => -g.x * s;\n  const wr = 26, pad = 18;  // the crank and its knob reach about 26 from the axle\n  const fronts = [{ x: sx(wheelG), face: false }, ...hands.map(h => ({ x: sx(h), face: true }))]\n    .sort((a, b) => a.x - b.x);\n  let R = 62;\n  for (let k = 1; k < fronts.length; k++) {\n    const d = fronts[k].x - fronts[k - 1].x;\n    R = Math.min(R, fronts[k].face && fronts[k - 1].face ? d / 2 - 4 : d - wr - 10);\n  }\n  R = Math.max(26, R);\n  const spans = fronts.map(f => [f.x - (f.face ? R : wr), f.x + (f.face ? R : wr)]);\n  gears.forEach(g => spans.push([sx(g) - g.t * K - 5, sx(g) + g.t * K + 5]));\n  const lo = Math.min(...spans.map(v => v[0])), hi = Math.max(...spans.map(v => v[1]));\n  const off = pad - lo, W = hi - lo + 2 * pad;\n  const yF = 20 + R + 4 + (way ? 12 : 0);\n  const behindY = Math.max(yF + R, yF + wr + 28) + 22;\n  // One row per layer of gears, the layer nearest the board first.\n  const zs = [...new Set(gears.map(g => g.z))].sort((a, b) => b - a);\n  const rowY = {};\n  let y = behindY + 10;\n  zs.forEach(z => {\n    const r = Math.max(...gears.filter(g => g.z === z).map(g => g.t * K));\n    y += (way ? 16 : 0) + r;\n    rowY[z] = y;\n    y += r + 40;\n  });\n  const H = y;\n  box.innerHTML = \'\';\n  const svg = mk(\'svg\', { viewBox: `0 0 ${W} ${H}`, class: \'toy-svg\', role: \'img\',\n    \'aria-label\': `the knob on the ${wheelG.t}-tooth gear, ` +\n      hands.map(h => `the ${h.role} on a ${h.t}-tooth gear`).join(\', \') }, box);\n  const label = (x, ly, text) => {\n    const t = mk(\'text\', { x, y: ly, \'font-size\': 8, \'font-weight\': 700, fill: \'#8a6d1f\',\n      \'font-family\': \'Helvetica, Arial, sans-serif\', \'letter-spacing\': \'0.06em\' }, svg);\n    t.textContent = text;\n  };\n  label(pad, 12, \'THE FRONT\');\n  label(pad, behindY, \'BEHIND THE BOARD\');\n\n  const wayOf = (g) => g.way === \'reverse\' ? OTHER : SAME;\n  const faces = hands.map(h => {\n    const xd = sx(h) + off, dots = dotsAttr || h.den;\n    mk(\'circle\', { cx: xd, cy: yF, r: R, fill: \'#fff6dc\', stroke: \'#e6cf8f\', \'stroke-width\': 3 }, svg);\n    const dotEls = [];\n    for (let k = 0; k < dots; k++) {\n      const [dx, dy] = at(R - 11, 180 + k * 360 / dots);\n      if (k === 0) {\n        dotEls.push(mk(\'circle\', { cx: xd + dx, cy: yF + dy, r: 9, fill: HOME,\n          stroke: \'#7a3b0c\', \'stroke-width\': 1.3, class: \'star\' }, svg));\n      } else {\n        dotEls.push(mk(\'circle\', { cx: xd + dx, cy: yF + dy, r: dots > 5 ? 5.5 : 7, fill: \'#fff\',\n          stroke: \'#222\', \'stroke-width\': 1.3 }, svg));\n      }\n    }\n    const armSpin = mk(\'g\', {}, mk(\'g\', { transform: `translate(${xd} ${yF})` }, svg));\n    const reach = h.short ? Math.max(18, R * 0.55) : R - 6;\n    if (!h.short) mk(\'circle\', { r: Math.min(24, R * 0.4), fill: \'#ffffff\', stroke: \'#b9b9b9\', \'stroke-width\': 2 }, armSpin);\n    mk(\'rect\', { x: -6, y: -14, width: 12, height: reach + 14, rx: 6,\n      fill: h.short ? \'#4ea8de\' : \'#1e66d0\', stroke: \'#0b3a80\', \'stroke-width\': 1.2 }, armSpin);\n    mk(\'circle\', { cx: 0, cy: reach - 2, r: 7, fill: \'#ffffff\', stroke: \'#0b3a80\', \'stroke-width\': 1.6 }, armSpin);\n    if (hands.length > 1) {\n      const t = mk(\'text\', { x: xd, y: yF - R - 6, \'text-anchor\': \'middle\', \'font-size\': 9,\n        \'font-weight\': 800, fill: \'#5e60ce\', \'font-family\': \'Helvetica, Arial, sans-serif\' }, svg);\n      t.textContent = h.role.toUpperCase();\n    }\n    if (way) turnArrow(svg, xd, yF, R + 8, h.way !== \'reverse\', wayOf(h));\n    return { h, armSpin, dotEls, dots };\n  });\n\n  // The crank: the azure 1x2 on the end of the knob\'s axle, the green\n  // knob on its round hole, pointing down at its home dot.\n  const xw = sx(wheelG) + off;\n  const wheelSpin = mk(\'g\', {}, mk(\'g\', { transform: `translate(${xw} ${yF})` }, svg));\n  mk(\'rect\', { x: -9, y: -9, width: 18, height: 36, rx: 9, fill: \'#4ea8de\',\n    stroke: \'#0b3a80\', \'stroke-width\': 1.4 }, wheelSpin);\n  mk(\'circle\', { r: 4.5, fill: \'#f2c94c\', stroke: \'#8a6d1f\', \'stroke-width\': 1 }, wheelSpin);\n  mk(\'circle\', { cx: 0, cy: 18, r: 11, fill: \'#1f7a43\', stroke: \'#0d3b1f\', \'stroke-width\': 1.6 }, wheelSpin);\n  mk(\'circle\', { cx: xw, cy: yF + wr + 16, r: 9, fill: HOME, stroke: \'#7a3b0c\', \'stroke-width\': 1.3 }, svg);\n  if (way) turnArrow(svg, xw, yF, wr + 2, true, SAME);\n\n  // Axles that carry a gear in more than one row: a dashed line between.\n  const byX = {};\n  gears.forEach(g => { (byX[g.x] = byX[g.x] || []).push(g); });\n  Object.values(byX).forEach(list => {\n    if (list.length < 2) return;\n    const ys = list.map(g => rowY[g.z]);\n    mk(\'line\', { x1: sx(list[0]) + off, x2: sx(list[0]) + off, y1: Math.min(...ys), y2: Math.max(...ys),\n      stroke: \'#8a8a8a\', \'stroke-width\': 4, \'stroke-dasharray\': \'5 4\' }, svg);\n  });\n\n  // Each row, left to right as seen from the front. Each neighbour pair\n  // gets its teeth phased so a tooth sits in a gap.\n  const drawn = [];\n  zs.forEach(z => {\n    const layer = gears.filter(g => g.z === z).sort((a, b) => sx(a) - sx(b));\n    const yB = rowY[z];\n    let rightIsTooth = true;\n    layer.forEach((g, i) => {\n      const d = drawGear(svg, sx(g) + off, yB, g.t, {});\n      const ph = i === 0 ? phase(g.t, 90, true) : phase(g.t, 270, !rightIsTooth);\n      d.teeth.setAttribute(\'transform\', `rotate(${ph})`);\n      const step = 360 / g.t;\n      rightIsTooth = Math.abs((((90 - ph) % step) + step) % step) < 0.01 ||\n        Math.abs((((90 - ph) % step) + step) % step - step) < 0.01;\n      if (g.role) {\n        const tag = mk(\'text\', { x: sx(g) + off, y: yB + g.t * K + 28, \'text-anchor\': \'middle\',\n          \'font-size\': 9, \'font-weight\': 800, fill: \'#5e60ce\', \'font-family\': \'Helvetica, Arial, sans-serif\' }, svg);\n        tag.textContent = g.role.toUpperCase();\n      }\n      const cap = mk(\'text\', { x: sx(g) + off, y: yB + g.t * K + 16, \'text-anchor\': \'middle\',\n        \'font-size\': 9, fill: way ? wayOf(g) : \'#555\', \'font-weight\': way ? 800 : 400,\n        \'font-family\': \'Helvetica, Arial, sans-serif\' }, svg);\n      if (way) turnArrow(svg, sx(g) + off, yB, g.t * K + 2 * K + 8, g.way !== \'reverse\', wayOf(g));\n      drawn.push({ g, d, cap });\n    });\n  });\n\n  const caption = document.createElement(\'div\');\n  caption.className = \'toy-caption\';\n  caption.textContent = `The knob turns the ${wheelG.t}-tooth gear. ` +\n    hands.map(h => `The ${h.role} is on ${hands.length > 1 ? \'a\' : \'the\'} ${h.t}-tooth gear.`).join(\' \');\n  const count = document.createElement(\'div\');\n  count.className = \'toy-count\';\n  box.append(caption, count);\n\n  const cap1 = (t) => t.charAt(0).toUpperCase() + t.slice(1);\n  const wayWord = (g) => g.way === \'reverse\' ? \'the other way\' : \'the same way\';\n  const angle = (g, turns) => turns * 360 * (g.num / g.den) * (g.way === \'reverse\' ? -1 : 1);\n  const toy = {\n    den: hands.reduce((m, h) => lcm(m, h.den), 1),\n    pose(turns) {\n      wheelSpin.setAttribute(\'transform\', `rotate(${turns * 360})`);\n      faces.forEach(f => f.armSpin.setAttribute(\'transform\', `rotate(${angle(f.h, turns)})`));\n      drawn.forEach(({ g, d }) => d.spin.setAttribute(\'transform\', `rotate(${angle(g, turns)})`));\n      if (way && turns > 0 && !box.classList.contains(\'moved\')) {\n        box.classList.add(\'moved\');\n        drawn.forEach(({ g, cap }) => {\n          cap.textContent = g.wheel ? \'clock way\' : (g.way === \'reverse\' ? \'other way\' : \'same way\');\n        });\n        count.innerHTML = hands.map(h => {\n          const n = h.pushes, word = n === 1 ? \'push\' : \'pushes\';\n          return `${cap1(\'the \' + h.role)} goes <b style="color:${wayOf(h)}">${wayWord(h)}</b>. ` +\n            `<b>${n}</b> ${word} from the knob: ${n % 2 ? \'odd\' : \'even\'}, so ${wayWord(h)}.`;\n        }).join(\'<br>\');\n      }\n    },\n    land(turns) {\n      if (way) return false;\n      count.innerHTML = hands.map(h => roundsText(turns, h.num, h.den, cap1(\'the \' + h.role))).join(\'<br>\') +\n        (hands.length === 1 ? ` <span style="color:#777">(${wheelG.t * turns} teeth pushed along the row)</span>` : \'\');\n      drawn.forEach(({ g, cap }) => { cap.textContent = turnsText(turns, g.num, g.den); });\n      let star = false;\n      faces.forEach(f => {\n        const deg = ((angle(f.h, turns) % 360) + 360) % 360, step = 360 / f.dots;\n        const k = Math.round(deg / step) % f.dots;\n        if (Math.abs(deg - Math.round(deg / step) * step) > 0.5) return;\n        const dot = f.dotEls[k];\n        if (k === 0) {\n          if (turns > 0) { dot.classList.remove(\'home\'); void dot.getBBox(); dot.classList.add(\'home\'); star = star || dot; }\n          return;\n        }\n        dot.setAttribute(\'fill\', DOT_COLORS[k % DOT_COLORS.length]);\n        dot.classList.remove(\'lit\'); void dot.getBBox(); dot.classList.add(\'lit\');\n      });\n      return star;\n    },\n    reset() {\n      faces.forEach(f => f.dotEls.forEach((d, k) => { if (k) d.setAttribute(\'fill\', \'#fff\'); d.classList.remove(\'lit\', \'home\'); }));\n      box.classList.remove(\'moved\');\n      drawn.forEach(({ cap }) => { cap.textContent = way ? \'\' : \'0\'; });\n      toy.pose(0);\n      count.innerHTML = way ? \'Turn the knob the way a clock goes. Watch which way each gear goes.\'\n        : (hands.length > 1 ? \'Turn the knob and watch both hands.\' : \'Turn the knob and watch the arm.\');\n    },\n  };\n  toy.reset();\n  return toy;\n}\n\nfunction buildFit(box) {\n  const a = +box.dataset.a, b = +box.dataset.b, ra = a * K, rb = b * K, stud = 16 * K;\n  const need = (a + b) / 16, holes = 6, pad = 20;\n  const W = pad * 2 + ra + stud * 4 + rb + 10, H = 2 * Math.max(ra, rb) + 70, cy = Math.max(ra, rb) + 18;\n  box.innerHTML = \'\';\n  const svg = mk(\'svg\', { viewBox: `0 0 ${W} ${H}`, class: \'toy-svg\', role: \'img\',\n    \'aria-label\': `${a} teeth next to ${b} teeth` }, box);\n  const x0 = pad + ra;\n  mk(\'rect\', { x: pad / 2, y: cy - 12, width: W - pad, height: 24, rx: 8, fill: \'#f2c94c\', stroke: \'#c9a227\' }, svg);\n  for (let k = -1; k < holes; k++) mk(\'circle\', { cx: x0 + k * stud, cy, r: 6, fill: \'#fff6dc\', stroke: \'#b08c1a\' }, svg);\n  const ga = drawGear(svg, x0, cy, a, {});\n  ga.teeth.setAttribute(\'transform\', `rotate(${phase(a, 90, true)})`);\n  const gb = drawGear(svg, x0 + 2 * stud, cy, b, {});\n  gb.teeth.setAttribute(\'transform\', `rotate(${phase(b, 270, false)})`);\n  gb.g.style.transition = \'transform .6s ease\';\n  const verdict = document.createElement(\'div\');\n  verdict.className = \'toy-verdict\';\n  const cap = document.createElement(\'div\');\n  cap.className = \'toy-caption\';\n  cap.textContent = `${a} teeth and ${b} teeth. Which holes work?`;\n  const row = document.createElement(\'div\');\n  row.className = \'fit-controls\';\n  const pick = (s) => {\n    gb.g.style.transform = `translate(${x0 + s * stud}px, ${cy}px)`;\n    gb.spin.classList.remove(\'jam\');\n    row.querySelectorAll(\'.fitpick\').forEach(btn => btn.classList.toggle(\'on\', +btn.dataset.s === s));\n    setTimeout(() => {\n      if (s * 16 < a + b) { verdict.className = \'toy-verdict jam\'; verdict.textContent = \'Jam! The teeth crash.\'; void gb.spin.getBBox(); gb.spin.classList.add(\'jam\'); }\n      else if (s * 16 > a + b) { verdict.className = \'toy-verdict miss\'; verdict.textContent = \'Miss! They do not touch.\'; }\n      else { verdict.className = \'toy-verdict fit\'; verdict.textContent = \'They fit!\'; }\n    }, 620);\n  };\n  for (let s = 1; s <= 4; s++) {\n    const btn = document.createElement(\'button\');\n    btn.type = \'button\'; btn.className = \'go fitpick\'; btn.dataset.s = s;\n    btn.textContent = s === 1 ? \'1 hole\' : `${s} holes`;\n    btn.addEventListener(\'click\', () => pick(s));\n    row.append(btn);\n  }\n  box.append(cap, verdict, row);\n  pick(Number.isInteger(need) ? need - 1 : Math.floor(need));\n  return null;\n}\n\nfunction confettiAt(el) {\n  const r = el.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;\n  for (let k = 0; k < 22; k++) {\n    const c = document.createElement(\'span\');\n    c.className = \'confetti\';\n    const ang = Math.random() * Math.PI * 2, dist = 60 + Math.random() * 120;\n    c.style.left = cx + \'px\'; c.style.top = cy + \'px\';\n    c.style.background = DOT_COLORS[k % DOT_COLORS.length];\n    c.style.setProperty(\'--dx\', Math.cos(ang) * dist + \'px\');\n    c.style.setProperty(\'--dy\', Math.sin(ang) * dist - 40 + \'px\');\n    document.body.appendChild(c);\n    setTimeout(() => c.remove(), 1300);\n  }\n}\n\nfunction lcm(a, b) { const g = (x, y) => y ? g(y, x % y) : x; return a / g(a, b) * b; }\n\nfunction setupAnswer(page) {\n  if (page._ready) return;\n  page._ready = true;\n  page._turns = 0;\n  page._toys = [];\n  page.querySelectorAll(\'.toy\').forEach(box => {\n    const kind = box.dataset.kind;\n    const toy = kind === \'fit\' ? buildFit(box) : kind === \'machine\' ? buildMachine(box) : buildRatio(box);\n    if (toy) page._toys.push(toy);\n  });\n  const ctl = page.querySelector(\'.toy-controls\');\n  if (!ctl) return;\n  const turnsEl = ctl.querySelector(\'.turns b\');\n  const nudge = +(ctl.dataset.step || 1);\n  const btns = [...ctl.querySelectorAll(\'button\')];\n  const period = page._toys.reduce((m, t) => lcm(m, t.den), 1);\n  const run = (target) => {\n    const start = page._turns, span = target - start;\n    if (span <= 0) return;\n    const per = Math.max(180, Math.min(1000, 7000 / span)), total = span < 1 ? 1400 : per * span;\n    let shown = Math.floor(start), t0 = null;\n    btns.forEach(b => b.disabled = true);\n    const ease = (t) => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;\n    const frame = (now) => {\n      if (t0 === null) t0 = now;\n      const t = Math.min(1, (now - t0) / total), cur = start + span * ease(t);\n      page._toys.forEach(toy => toy.pose(cur));\n      while (shown < Math.floor(cur + 1e-9)) {\n        shown += 1;\n        if (turnsEl) turnsEl.textContent = shown;\n        page._toys.forEach(toy => { const star = toy.land(shown); if (star) confettiAt(star); });\n      }\n      if (t < 1) requestAnimationFrame(frame);\n      else { page._turns = target; btns.forEach(b => b.disabled = false); }\n    };\n    requestAnimationFrame(frame);\n  };\n  ctl.querySelector(\'.once\').addEventListener(\'click\', () => run(page._turns + nudge));\n  const home = ctl.querySelector(\'.home\');\n  if (home) home.addEventListener(\'click\', () => run((Math.floor(page._turns / period) + 1) * period));\n  ctl.querySelector(\'.reset\').addEventListener(\'click\', () => {\n    page._turns = 0; if (turnsEl) turnsEl.textContent = \'0\'; page._toys.forEach(toy => toy.reset());\n  });\n}\n\nfunction showGuess(page) {\n  const out = page.querySelector(\'.your-guess\');\n  if (!out) return;\n  // Keyed by rung, not card number, so reordering the cards cannot show\n  // one card\'s guess on another card\'s answer.\n  const g = sessionStorage.getItem(\'guess-\' + out.dataset.key);\n  out.textContent = !g ? \'\' : (g === \'said it\' ? \'You said your answer out loud. Now check it!\'\n    : `You guessed: ${g}. Turn the knob and see!`);\n}\n\ndocument.querySelectorAll(\'.guess\').forEach(panel => {\n  const said = panel.querySelector(\'.guess-said\');\n  panel.querySelectorAll(\'.chip\').forEach(chip => chip.addEventListener(\'click\', () => {\n    panel.querySelectorAll(\'.chip\').forEach(c => c.classList.remove(\'picked\'));\n    void chip.offsetWidth;\n    chip.classList.add(\'picked\');\n    sessionStorage.setItem(\'guess-\' + panel.dataset.key, chip.dataset.guess);\n    said.textContent = chip.dataset.guess === \'said it\' ? \'Great! Now tap See the answer.\'\n      : `You picked ${chip.dataset.guess}. Tap See the answer!`;\n  }));\n});\n'


PAGES_META = re.compile(r"^0\s+!PAGES\s+(WHEEL|ARM)\s+(\S+)(?:\s+(SHORT))?\s*$", re.I | re.M)
_LIBRARY = None
_MACHINES: dict[str, dict | None] = {}


def machine_data(path: Path) -> dict | None:
    """The gear train a solution model really has, for the pictures.

    `0 !PAGES WHEEL part` names the gear the crank (the knob) rides on. Each
    `0 !PAGES ARM part[#n] [SHORT]` names a gear that carries a hand; a
    clock with two hands has two ARM lines, fast hand first. Every other
    number comes from ldrcheck: the gears and where they sit come from the
    model, and how far each one turns for one turn of the wheel comes from
    the same gear-train code that checks RATIO. Gears keyed to one axle
    turn together, and each gear carries how many pushes (meshes) it is
    from the wheel: two gears on one axle are not a push.
    """
    key = str(path.resolve())
    if key in _MACHINES:
        return _MACHINES[key]
    _MACHINES[key] = None
    if not path.is_file():
        return None
    wheel_ref = None
    arm_refs: list[tuple[str, bool]] = []
    for m in PAGES_META.finditer(path.read_text()):
        if m.group(1).upper() == "WHEEL":
            wheel_ref = m.group(2)
        else:
            arm_refs.append((m.group(2), bool(m.group(3))))
    if wheel_ref is None or not arm_refs:
        return None
    global _LIBRARY
    if _LIBRARY is None:
        _LIBRARY = ldrcheck.Library(ldrcheck.LIBRARY)
    parts = ldrcheck.load_model(path, _LIBRARY, None)
    meshes = ldrcheck.parse_directives(path).meshes
    solids = {p.index: ldrcheck.solid_voxels(p) for p in parts if p.tris}
    found = ldrcheck.joints(parts, _LIBRARY, solids)
    wheel, _ = ldrcheck._pick_gear(parts, wheel_ref)
    arms = [ldrcheck._pick_gear(parts, ref)[0] for ref, _short in arm_refs]
    if wheel is None or any(a is None for a in arms):
        return None
    gears = [
        p for p in parts
        if ldrcheck.part_teeth(p.part) and ldrcheck.part_mesh(p.part) == "parallel"
    ]
    pushes: dict[int, int] = {}
    row = []
    for g in gears:
        got = ldrcheck._gear_train(parts, found, meshes, wheel.index, g.index, pushes)
        if isinstance(got, str):
            continue
        num, den, flips, _bent = got
        arm = next((k + 1 for k, a in enumerate(arms) if a.index == g.index), 0)
        copies = [p.index for p in ldrcheck._instances(parts, g.part)]
        row.append({
            "t": ldrcheck.part_teeth(g.part),
            "part": g.part.lower(),
            "n": copies.index(g.index) + 1,  # which copy, in file order: RATIO's #n
            "x": g.offset[0],
            "z": g.offset[2],
            "num": num,
            "den": den,
            "way": "reverse" if flips else "same",
            "pushes": pushes.get(g.index, 0),
            "wheel": g.index == wheel.index,
            "arm": arm,
            "short": arm_refs[arm - 1][1] if arm else False,
        })
    if len(arms) == 1:
        names = ["arm"]
    else:
        speed = sorted(range(len(arms)), key=lambda k: -next(
            g["num"] / g["den"] for g in row if g["arm"] == k + 1))
        names = [""] * len(arms)
        for rank, k in enumerate(speed):
            names[k] = "fast hand" if rank == 0 else ("slow hand" if rank == len(arms) - 1 else "hand")
    for g in row:
        g["role"] = "knob" if g["wheel"] else (names[g["arm"] - 1] if g["arm"] else "")
    # From the front, +X is on the left; the layer nearest the board first.
    row.sort(key=lambda d: (-d["x"], -d["z"]))
    _MACHINES[key] = {"gears": row, "short": arm_refs[0][1]}
    return _MACHINES[key]


def card_machines(build: Path, card: "Challenge") -> list[tuple[str, dict]]:
    out = []
    for name in card.solutions:
        data = machine_data(build / name)
        if data:
            out.append((name, data))
    return out


def gear_png(part: str) -> str:
    return f"renders/gear-{Path(part).stem}.png"


def model_gears(build: Path) -> list[tuple[str, int]]:
    """Toothed parts in model.ldr, smallest first, with the colour each is
    drawn in there."""
    seen: dict[str, int] = {}
    model = build / "model.ldr"
    if not model.is_file():
        return []
    for line in model.read_text().splitlines():
        fields = line.split()
        if len(fields) < 15 or fields[0] != "1":
            continue
        part = fields[-1].lower()
        if ldrcheck.part_mesh(part) == "parallel" and part not in seen:
            seen[part] = int(fields[1])
    return sorted(seen.items(), key=lambda kv: ldrcheck.part_teeth(kv[0]) or 0)


def card_gears(card: "Challenge") -> list[str]:
    out: list[str] = []
    for claim in card.claims:
        if claim is None:
            continue
        for ref in (claim.driver, claim.driven):
            part = _gear_part(ref)
            if part not in out:
                out.append(part)
    return out


def all_gear_parts(build: Path, cards: list["Challenge"]) -> dict[str, int]:
    colours = dict(model_gears(build))
    wanted: dict[str, int] = {}
    if cards:
        for part, colour in colours.items():
            wanted[part] = colour
    for card in cards:
        for part in card_gears(card):
            wanted.setdefault(part, colours.get(part, 0))
    return wanted


def _gear_figures(build: Path, parts: list, big: bool = False, rel: str = "") -> str:
    """`parts` is part names, or (part, label) pairs; a label such as
    "knob" or "arm" goes under the tooth count. `rel` is the path from
    the preview to `build`: empty, or a part's folder in a deck."""
    figs = []
    for item in parts:
        part, role = (item, "") if isinstance(item, str) else item
        teeth = ldrcheck.part_teeth(part)
        if not teeth:
            continue
        png = gear_png(part)
        # Every render is zoomed to fill its frame, so put the real size
        # back: tip radius is 1.25 LDU per tooth plus about 2, and the
        # 36-tooth gear (47 LDU) is full size.
        scale = (1.25 * teeth + 2) / 47
        img = (
            f'<img src="{_esc(rel + png)}" alt="{teeth}-tooth gear" style="--s:{scale:.3f}">'
            if (build / png).is_file()
            else f'<div class="gear-missing">{teeth}</div>'
        )
        tag = f'<span class="gear-role">{_esc(role)}</span>' if role else ""
        figs.append(
            f'<figure class="gear-card{" big" if big else ""}">{img}'
            f"<figcaption><b>{teeth}</b> teeth{tag}</figcaption></figure>"
        )
    return "".join(figs)


# Static lesson diagrams. Same tooth pitch as the toy clocks (K pixels per
# tooth of pitch radius), drawn once into the HTML so the PDF shows them too.
_LESSON_K = 2.0
_LESSON_FILL = {12: "#2b2b2b", 20: "#d4a76a", 28: "#a3a8ad", 36: "#2b2b2b"}
_LESSON_HI = "#f4a261"
_LESSON_PUSH = "#e63946"
_SAME_WAY = "#2a9d8f"
_OTHER_WAY = "#9b5de5"


def _lesson_at(r: float, deg: float) -> tuple[float, float]:
    a = math.radians(deg)
    return r * math.sin(a), -r * math.cos(a)


def _lesson_gear_path(teeth: int, r: float) -> str:
    k = _LESSON_K
    ro, ri, step = r + 2 * k, r - 2.4 * k, 360 / teeth
    pts: list[str] = []
    for i in range(teeth):
        c = i * step
        for rr, dd in ((ri, -0.32), (ro, -0.14), (ro, 0.14), (ri, 0.32)):
            x, y = _lesson_at(rr, c + dd * step)
            pts.append(f"{'L' if pts else 'M'}{x:.2f},{y:.2f}")
    return "".join(pts) + "Z"


def _lesson_hi_teeth(
    cx: float, cy: float, teeth: int, which: range, fill: str, phase_deg: float = 0.0
) -> str:
    """Paint a contiguous run of teeth on top of an already-drawn gear."""
    r = teeth * _LESSON_K
    k = _LESSON_K
    ro, ri, step = r + 2 * k, r - 2.4 * k, 360 / teeth
    pts: list[str] = []
    for i in which:
        c = i * step
        for rr, dd in ((ri, -0.32), (ro, -0.14), (ro, 0.14), (ri, 0.32)):
            x, y = _lesson_at(rr, c + dd * step)
            pts.append(f"{'L' if pts else 'M'}{x:.2f},{y:.2f}")
    if not pts:
        return ""
    return (
        f'<g transform="translate({cx:.1f} {cy:.1f}) rotate({phase_deg:.2f})">'
        f'<path d="{"".join(pts)}Z" fill="{fill}" stroke="#111" '
        f'stroke-width="0.8" opacity="0.92"/></g>'
    )


def _lesson_gear(
    cx: float,
    cy: float,
    teeth: int,
    *,
    fill: str | None = None,
    hi_teeth: range | None = None,
    hi_fill: str = _LESSON_HI,
    label: bool = True,
    phase_deg: float = 0.0,
) -> str:
    r = teeth * _LESSON_K
    body = _LESSON_FILL.get(teeth, "#666") if fill is None else fill
    ink = "#3b2a12" if teeth == 20 else "#fff"
    bits = [
        f'<g transform="translate({cx:.1f} {cy:.1f}) rotate({phase_deg:.2f})">',
        f'<path d="{_lesson_gear_path(teeth, r)}" fill="{body}" stroke="#111" '
        f'stroke-width="1.2"/>',
        f'<circle r="{r * 0.58:.1f}" fill="none" stroke="rgba(255,255,255,.28)" '
        f'stroke-width="2"/>',
        "</g>",
    ]
    if hi_teeth is not None:
        bits.append(_lesson_hi_teeth(cx, cy, teeth, hi_teeth, hi_fill, phase_deg))
    if label:
        bits.append(
            f'<text x="{cx:.1f}" y="{cy + max(5, r * 0.12):.1f}" text-anchor="middle" '
            f'font-size="{max(14, r * 0.38):.0f}" font-weight="800" fill="{ink}" '
            f'font-family="Helvetica, Arial, sans-serif">{teeth}</text>'
        )
    return "\n".join(bits)


def _lesson_arrow(cx: float, cy: float, r: float, cw: bool, color: str) -> str:
    a0, a1 = (-40, 40) if cw else (40, -40)
    x0, y0 = _lesson_at(r, a0)
    x1, y1 = _lesson_at(r, a1)
    sweep = 1 if cw else 0
    t = math.radians(a1)
    s = 1 if cw else -1
    tx, ty = s * math.cos(t), s * math.sin(t)
    nx, ny = math.sin(t), -math.cos(t)
    pts = (
        f"{x1 + tx * 10:.1f},{y1 + ty * 10:.1f} "
        f"{x1 + nx * 7:.1f},{y1 + ny * 7:.1f} "
        f"{x1 - nx * 7:.1f},{y1 - ny * 7:.1f}"
    )
    return (
        f'<g transform="translate({cx:.1f} {cy:.1f})">'
        f'<path d="M{x0:.1f},{y0:.1f} A{r:.1f},{r:.1f} 0 0 {sweep} {x1:.1f},{y1:.1f}" '
        f'fill="none" stroke="{color}" stroke-width="4" stroke-linecap="round"/>'
        f'<polygon points="{pts}" fill="{color}"/></g>'
    )


def _lesson_push_mark(x0: float, y0: float, x1: float, y1: float) -> str:
    """A wide pill at the mesh so the word 'push' is never clipped."""
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    w, h = 52, 22
    return (
        f'<rect x="{mx - w / 2:.1f}" y="{my - h / 2:.1f}" width="{w}" height="{h}" '
        f'rx="11" fill="{_LESSON_PUSH}" stroke="#7a1218" stroke-width="1"/>'
        f'<text x="{mx:.1f}" y="{my + 5:.1f}" text-anchor="middle" font-size="13" '
        f'font-weight="800" fill="#fff" font-family="Helvetica, Arial, sans-serif">'
        f"push</text>"
    )


def _lesson_caption(
    x: float,
    y: float,
    text: str,
    *,
    size: int = 13,
    fill: str = "#444",
    anchor: str = "middle",
) -> str:
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-size="{size}" '
        f'font-weight="700" fill="{fill}" font-family="Helvetica, Arial, sans-serif">'
        f"{_esc(text)}</text>"
    )


def lesson_diagram_svg(name: str) -> str:
    """Inline SVG for one lesson diagram key. Unknown keys draw a blank."""
    k = _LESSON_K
    if name == "push":
        # 12 next to 36, arrows opposite, one push mark. Extra pad so the
        # turn arrows and foot captions stay inside the viewBox.
        ra, rb = 12 * k, 36 * k
        pad_x, pad_top, foot = 36, 28, 44
        cy = pad_top + rb
        gap = 56  # room for the push pill between the gears
        xa = pad_x + ra
        xb = xa + ra + gap + rb
        w = xb + rb + pad_x
        h = cy + rb + foot
        body = (
            _lesson_gear(xa, cy, 12, phase_deg=0)
            + _lesson_gear(xb, cy, 36, phase_deg=180 / 36)
            + _lesson_arrow(xa, cy, ra + 14, True, _SAME_WAY)
            + _lesson_arrow(xb, cy, rb + 14, False, _OTHER_WAY)
            + _lesson_push_mark(xa + ra + 4, cy, xb - rb - 4, cy)
            + _lesson_caption(xa, cy + rb + 28, "knob · clock way", size=14, fill=_SAME_WAY)
            + _lesson_caption(xb, cy + rb + 28, "arm · other way", size=14, fill=_OTHER_WAY)
        )
        return (
            f'<svg viewBox="0 0 {w:.0f} {h:.0f}" class="lesson-svg" role="img" '
            f'aria-label="one push flips the turn">{body}</svg>'
        )

    if name in ("thirds", "still3"):
        # Big 36 with three groups of 12 highlighted; small 12 on the left.
        r = 36 * k
        ra = 12 * k
        pad_x, pad_top, foot = 24, 20, 58 if name == "still3" else 44
        gap = 56
        xa = pad_x + ra
        cx = xa + ra + gap + r
        cy = pad_top + r
        w = cx + r + pad_x
        h = cy + r + foot
        colors = ("#f4a261", "#e9c46a", "#2a9d8f")
        body = [_lesson_gear(cx, cy, 36, label=False)]
        for g, col in enumerate(colors):
            body.append(_lesson_hi_teeth(cx, cy, 36, range(g * 12, g * 12 + 12), col))
        body.append(
            f'<text x="{cx:.1f}" y="{cy + 8:.1f}" text-anchor="middle" font-size="28" '
            f'font-weight="800" fill="#fff" font-family="Helvetica, Arial, sans-serif">36</text>'
        )
        body.append(_lesson_gear(xa, cy, 12, phase_deg=0))
        body.append(_lesson_push_mark(xa + ra + 4, cy, cx - r - 4, cy))
        legend_y = cy + r + 26
        body.append(
            _lesson_caption(
                (xa + cx) / 2, legend_y, "12 + 12 + 12 = 36", size=16, fill="#7a3b0c"
            )
        )
        if name == "still3":
            body.append(
                _lesson_caption(
                    (xa + cx) / 2, h - 14, "Middle gears do not change this.",
                    size=14, fill="#5e60ce",
                )
            )
        return (
            f'<svg viewBox="0 0 {w:.0f} {h:.0f}" class="lesson-svg" role="img" '
            f'aria-label="12 teeth three times make 36">{"".join(body)}</svg>'
        )

    if name == "home":
        R, pad, gap = 48, 18, 28
        foot = 36
        w = pad * 2 + 3 * (2 * R) + 2 * gap
        h = pad + 2 * R + foot
        cy = pad + R
        body = []
        for i, label in enumerate(("1/3", "2/3", "3/3 · home")):
            xd = pad + R + i * (2 * R + gap)
            body.append(
                f'<circle cx="{xd}" cy="{cy}" r="{R}" fill="#fff6dc" stroke="#e6cf8f" stroke-width="3"/>'
            )
            hx, hy = _lesson_at(R - 10, 180)
            body.append(
                f'<circle cx="{xd + hx:.1f}" cy="{cy + hy:.1f}" r="8" fill="#fe8a18" '
                f'stroke="#7a3b0c" stroke-width="1.2"/>'
            )
            ang = (i + 1) * 120
            body.append(
                f'<g transform="translate({xd} {cy}) rotate({ang})">'
                f'<rect x="-5" y="-12" width="10" height="{R - 4}" rx="5" fill="#1e66d0" '
                f'stroke="#0b3a80" stroke-width="1.2"/>'
                f'<circle cx="0" cy="{R - 8}" r="6" fill="#fff" stroke="#0b3a80" stroke-width="1.4"/>'
                f"</g>"
            )
            body.append(
                _lesson_caption(
                    xd, cy + R + 24, label, size=15,
                    fill="#2a9d8f" if i == 2 else "#444",
                )
            )
        return (
            f'<svg viewBox="0 0 {w} {h}" class="lesson-svg" role="img" '
            f'aria-label="arm walks home in three turns">{"".join(body)}</svg>'
        )

    if name == "pass":
        teeth = [12, 20, 28, 36]
        rs = [t * k for t in teeth]
        pad, gap, foot = 24, 58, 40
        cy = pad + max(rs) + 8
        xs: list[float] = []
        x = pad
        for r in rs:
            xs.append(x + r)
            x += 2 * r + gap
        w = x - gap + pad
        h = cy + max(rs) + foot
        body = []
        for i, (t, r, cx) in enumerate(zip(teeth, rs, xs)):
            # Highlight under the tooth count so the number stays readable.
            body.append(_lesson_gear(cx, cy, t, label=False))
            body.append(_lesson_hi_teeth(cx, cy, t, range(0, min(12, t)), _LESSON_HI))
            # Pale highlight gears need dark ink; dark gears keep white.
            ink = "#3b2a12" if t in (12, 20) else "#fff"
            body.append(
                f'<text x="{cx:.1f}" y="{cy + max(5, r * 0.12):.1f}" text-anchor="middle" '
                f'font-size="{max(14, r * 0.38):.0f}" font-weight="800" fill="{ink}" '
                f'font-family="Helvetica, Arial, sans-serif">{t}</text>'
            )
            if i < len(xs) - 1:
                body.append(
                    _lesson_push_mark(cx + r + 6, cy, xs[i + 1] - rs[i + 1] - 6, cy)
                )
        body.append(
            _lesson_caption(w / 2, h - 14, "12 teeth walk the whole row", size=15, fill="#5e60ce")
        )
        return (
            f'<svg viewBox="0 0 {w:.0f} {h:.0f}" class="lesson-svg" role="img" '
            f'aria-label="twelve teeth pass along four gears">{"".join(body)}</svg>'
        )

    if name == "tan9":
        ra, rb = 20 * k, 36 * k
        pad_x, pad_top, foot = 28, 24, 64
        gap = 56
        cy = pad_top + rb
        xa = pad_x + ra
        xb = xa + ra + gap + rb
        w = xb + rb + pad_x
        h = cy + rb + foot
        body = (
            _lesson_gear(xa, cy, 20, hi_teeth=range(0, 20), hi_fill=_LESSON_HI)
            + _lesson_gear(
                xb, cy, 36, hi_teeth=range(0, 20), hi_fill=_LESSON_HI, phase_deg=180 / 36
            )
            + _lesson_push_mark(xa + ra + 4, cy, xb - rb - 4, cy)
            + _lesson_caption(xa, cy + rb + 26, "knob on 20", size=14)
            + _lesson_caption(xb, cy + rb + 26, "20 of 36 = 5/9", size=14, fill="#5e60ce")
            + _lesson_caption(
                w / 2, h - 16, "Home in 9 turns · arm goes 5 times",
                size=14, fill="#2a9d8f",
            )
        )
        return (
            f'<svg viewBox="0 0 {w:.0f} {h:.0f}" class="lesson-svg" role="img" '
            f'aria-label="twenty teeth into thirty-six">{body}</svg>'
        )

    if name == "stuck":
        r36, r12 = 36 * k, 12 * k
        pad = 28
        y1 = pad + r36 + 18
        y2 = y1 + r36 + 56 + r12
        x_stack = pad + r36 + 40  # room for "same axle" labels on the left
        x_slow = x_stack + r12 + r36 + 56
        w = x_slow + r36 + pad
        h = y2 + r36 + 40
        body = (
            _lesson_gear(x_stack, y1, 36)
            + _lesson_gear(x_stack, y2, 12)
            + f'<line x1="{x_stack:.1f}" y1="{y1:.1f}" x2="{x_stack:.1f}" y2="{y2:.1f}" '
            f'stroke="#8a8a8a" stroke-width="4" stroke-dasharray="6 5"/>'
            + _lesson_gear(x_slow, y2, 36, phase_deg=180 / 36)
            + _lesson_push_mark(x_stack + r12 + 4, y2, x_slow - r36 - 4, y2)
            + _lesson_caption(x_stack, y1 - r36 - 10, "fast hand", size=14, fill="#5e60ce")
            + _lesson_caption(
                pad + 4, (y1 + y2) / 2 - 6, "same axle", size=13, fill="#8a6d1f", anchor="start"
            )
            + _lesson_caption(
                pad + 4, (y1 + y2) / 2 + 12, "not a push", size=13, fill="#8a6d1f", anchor="start"
            )
            + _lesson_caption(x_slow, y2 + r36 + 26, "slow hand", size=14, fill="#5e60ce")
        )
        return (
            f'<svg viewBox="0 0 {w:.0f} {h:.0f}" class="lesson-svg" role="img" '
            f'aria-label="stacked gears share an axle">{body}</svg>'
        )

    if name == "sameway":
        r12, r36 = 12 * k, 36 * k
        pad = 28
        gap = 56
        y_fast = pad + r36 + 10
        y_slow = y_fast + r36 + 52 + r12
        x_knob = pad + r12
        x_fast = x_knob + r12 + gap + r36
        x_stuck = x_fast
        x_slow = x_stuck + r12 + gap + r36
        w = x_slow + r36 + pad
        h = y_slow + r36 + 44
        body = (
            _lesson_gear(x_knob, y_fast, 12)
            + _lesson_gear(x_fast, y_fast, 36, phase_deg=180 / 36)
            + _lesson_push_mark(x_knob + r12 + 4, y_fast, x_fast - r36 - 4, y_fast)
            + _lesson_arrow(x_knob, y_fast, r12 + 12, True, _SAME_WAY)
            + _lesson_arrow(x_fast, y_fast, r36 + 12, False, _OTHER_WAY)
            + _lesson_gear(x_stuck, y_slow, 12)
            + _lesson_gear(x_slow, y_slow, 36, phase_deg=180 / 36)
            + f'<line x1="{x_fast:.1f}" y1="{y_fast:.1f}" '
            f'x2="{x_stuck:.1f}" y2="{y_slow:.1f}" '
            f'stroke="#8a8a8a" stroke-width="4" stroke-dasharray="6 5"/>'
            + _lesson_push_mark(x_stuck + r12 + 4, y_slow, x_slow - r36 - 4, y_slow)
            + _lesson_arrow(x_slow, y_slow, r36 + 12, True, _SAME_WAY)
            + _lesson_caption(x_knob, y_fast + r36 + 24, "knob", size=13, fill=_SAME_WAY)
            + _lesson_caption(x_fast, y_fast + r36 + 24, "fast · 1 push", size=13, fill=_OTHER_WAY)
            + _lesson_caption(
                x_slow, y_slow + r36 + 26, "slow · 2 pushes · same way",
                size=13, fill=_SAME_WAY,
            )
        )
        return (
            f'<svg viewBox="0 0 {w:.0f} {h:.0f}" class="lesson-svg" role="img" '
            f'aria-label="two pushes means the same way">{body}</svg>'
        )

    if name == "ninth":
        R, pad, gap = 52, 20, 40
        foot = 72
        w = pad * 2 + 4 * R + gap
        h = pad + 2 * R + foot
        cy = pad + R
        body = []
        for i, (label, ang, color) in enumerate(
            (("fast hand · 1/3", 120, "#1e66d0"), ("slow hand · 1/9", 40, "#2a9d8f"))
        ):
            xd = pad + R + i * (2 * R + gap)
            body.append(
                f'<circle cx="{xd}" cy="{cy}" r="{R}" fill="#fff6dc" stroke="#e6cf8f" stroke-width="3"/>'
            )
            hx, hy = _lesson_at(R - 10, 180)
            body.append(
                f'<circle cx="{xd + hx:.1f}" cy="{cy + hy:.1f}" r="8" fill="#fe8a18" '
                f'stroke="#7a3b0c" stroke-width="1.2"/>'
            )
            if i == 1:
                for t in range(9):
                    tx, ty = _lesson_at(R - 4, 180 + t * 40)
                    body.append(
                        f'<circle cx="{xd + tx:.1f}" cy="{cy + ty:.1f}" r="2.2" fill="#bbb"/>'
                    )
            body.append(
                f'<g transform="translate({xd} {cy}) rotate({ang})">'
                f'<rect x="-5" y="-12" width="10" height="{R - 4}" rx="5" fill="{color}" '
                f'stroke="#0b3a80" stroke-width="1.2"/>'
                f'<circle cx="0" cy="{R - 8}" r="6" fill="#fff" stroke="#0b3a80" stroke-width="1.4"/>'
                f"</g>"
            )
            body.append(_lesson_caption(xd, cy + R + 22, label, size=14, fill=color))
        body.append(
            _lesson_caption(w / 2, h - 18, "1/3 of 1/3 = 1/9", size=16, fill="#5e60ce")
        )
        return (
            f'<svg viewBox="0 0 {w} {h}" class="lesson-svg" role="img" '
            f'aria-label="a third of a third is one ninth">{"".join(body)}</svg>'
        )

    return (
        f'<svg viewBox="0 0 200 80" class="lesson-svg" role="img" aria-label="lesson">'
        f'<text x="100" y="48" text-anchor="middle" font-size="16" fill="#888">'
        f"{_esc(name)}</text></svg>"
    )


def check_lesson(build: Path, problems: list[str]) -> list[LessonPage]:
    pages = parse_lesson(build / "lesson.md")
    if not pages:
        return pages
    _contiguous([p.number for p in pages], "lesson.md", problems)
    deck = _deck_root(build)
    for lp in pages:
        who = lp.who.strip().split()[0].lower()
        if who not in CAST_FILES:
            problems.append(f"lesson {lp.number}: unknown who {lp.who!r}")
        else:
            png = deck / "renders" / CAST_FILES[who]
            if not png.is_file():
                problems.append(f"lesson {lp.number}: missing {png.relative_to(deck)}")
        if lp.diagram not in LESSON_DIAGRAMS:
            problems.append(
                f"lesson {lp.number}: unknown diagram {lp.diagram!r} "
                f"(want one of {sorted(LESSON_DIAGRAMS)})"
            )
        if not lp.title.strip():
            problems.append(f"lesson {lp.number}: empty title")
        if not lp.copy.strip():
            problems.append(f"lesson {lp.number}: empty copy")
    return pages


def lesson_pages(build: Path, rel: str = "") -> list[str]:
    """Worked-example pages. Avatars live on the deck root's renders/.
    `rel` is unused: preview.html is always served from the deck root."""
    del rel  # kept so callers can pass the same args as meet/card helpers
    pages_md = parse_lesson(build / "lesson.md")
    if not pages_md:
        return []
    deck = _deck_root(build)
    out: list[str] = []
    for lp in pages_md:
        who = lp.who.strip().split()[0]
        key = who.lower()
        cast = CAST_FILES.get(key, "")
        if cast and (deck / "renders" / cast).is_file():
            avatar = (
                f'<img class="lesson-cast" src="{_esc("renders/" + cast)}" '
                f'alt="{_esc(who)}">'
            )
        else:
            avatar = f'<div class="lesson-cast missing">{_esc(who)}</div>'
        diagram = lesson_diagram_svg(lp.diagram)
        out.append(
            f"""
<section class="page lesson" data-lesson="{lp.number}" hidden>
  <header>
    <span class="badge card-kind lesson-badge">LESSON</span>
    <h1>{_esc(lp.title)}</h1>
  </header>
  <div class="lesson-body">
    <aside class="lesson-who">
      {avatar}
      <p class="lesson-name">{_esc(who)}</p>
      <p class="lesson-copy">{_esc(lp.copy)}</p>
    </aside>
    <div class="lesson-art">{diagram}</div>
  </div>
  <footer>
    <p class="check">Look at the real clock while you read this.</p>
    <div class="nav">
      <button type="button" class="back">Back</button>
      <button type="button" class="next">Next</button>
    </div>
  </footer>
</section>"""
        )
    return out


def meet_page(build: Path, rel: str = "") -> str:
    parts = [part for part, _ in model_gears(build)]
    if not parts:
        return ""
    return f"""
<section class="page meet" data-meet="1" hidden>
  <header>
    <span class="badge card-kind meet-badge">GEARS</span>
    <h1>Meet the gears</h1>
  </header>
  <div class="meet-row">{_gear_figures(build, parts, big=True, rel=rel)}</div>
  <p class="meet-note">The number is how many teeth each gear has. No need to count them.
  The gear with more teeth is the bigger one.</p>
  <footer>
    <p class="check">These are the gears on the back of the clock.</p>
    <div class="nav">
      <button type="button" class="back">Back</button>
      <button type="button" class="next">Next</button>
    </div>
  </footer>
</section>"""


def _strip_items(build: Path, card: "Challenge") -> list:
    """The gears on the card's machine, in the same order as the picture
    of it, with the knob's and the arm's gear named. A card with no
    machine (a fit card) shows its gears smallest first."""
    machines = card_machines(build, card)
    if machines:
        return [(g["part"], g["role"]) for g in machines[0][1]["gears"]]
    return sorted(card_gears(card), key=lambda part: ldrcheck.part_teeth(part) or 0)


def _teeth(ref: str) -> int:
    return ldrcheck.part_teeth(_gear_part(ref)) or 0


def _guess_html(card: Challenge) -> str:
    """The tap-to-guess panel. Nothing here knows the answer."""
    n = card.number
    if card.asks == "number":
        chips = "".join(
            f'<button type="button" class="chip" data-guess="{k}" '
            f'style="--chip:{DIAL_COLORS[(k - 1) % len(DIAL_COLORS)]}">{k}</button>'
            for k in range(1, 13)
        )
        inner = f'<div class="chips">{chips}</div>'
    elif card.asks == "way":
        inner = (
            '<div class="chips big">'
            '<button type="button" class="chip way" data-guess="the same way">'
            '<svg viewBox="-20 -20 40 40" aria-hidden="true"><path d="M 0 -13 A 13 13 0 1 1 -12.4 4" '
            'fill="none" stroke="currentColor" stroke-width="4"/><path d="M -18 0 L -12 6 L -6 0 Z" '
            'fill="currentColor"/></svg><span>Same way</span></button>'
            '<button type="button" class="chip way" data-guess="the other way">'
            '<svg viewBox="-20 -20 40 40" aria-hidden="true"><path d="M 0 -13 A 13 13 0 1 0 12.4 4" '
            'fill="none" stroke="currentColor" stroke-width="4"/><path d="M 18 0 L 12 6 L 6 0 Z" '
            'fill="currentColor"/></svg><span>Other way</span></button>'
            "</div>"
        )
    elif card.asks == "yesno":
        inner = (
            '<div class="chips big">'
            '<button type="button" class="chip yes" data-guess="yes">Yes</button>'
            '<button type="button" class="chip no" data-guess="no">No</button>'
            "</div>"
        )
    else:
        inner = (
            '<div class="say-bubble"><span>Say it out loud first.</span>'
            '<button type="button" class="chip said" data-guess="said it">I said it!</button></div>'
        )
    return (
        f'<div class="guess" data-card="{n}" data-key="{_esc(card.rung)}">'
        '<p class="guess-title">What do you think?</p>'
        f"{inner}"
        '<p class="guess-said" aria-live="polite"></p>'
        "</div>"
    )


def _toy_html(build: Path, card: Challenge, rel: str = "") -> str:
    """One moving picture per claim, built by the page's script from these
    numbers. The numbers come from the claim, which the checker has already
    matched against a model, so the picture cannot say something the model
    does not. Without the script (the PDF) the solution render shows."""
    face = next((c.driven for c in card.claims if c is not None), "")
    fallback = "".join(
        f'<img class="shot" src="{_esc(rel + solution_png(name))}" alt="the machine">'
        for name in card.solutions[:1]
        if (build / solution_png(name)).is_file()
    )
    toys = []
    way = card.asks == "way"
    machines = card_machines(build, card)
    for name, data in machines:
        # Only the home dot on a "which way" face: thirds would answer the
        # next card. Otherwise each hand's face gets as many dots as its
        # gear takes turns to come home, unless the card names a dial.
        dots = 1 if way else card.dial
        payload = _esc(json.dumps(data))
        mode = ' data-mode="way"' if way else ""
        toys.append(
            f'<div class="toy" data-kind="machine" data-machine="{payload}" '
            f'data-dots="{dots}"{mode}>{fallback}</div>'
        )
    fits = []
    for claim in card.claims:
        if claim is None:
            continue
        if machines and claim.kind == "ratio":
            continue
        ta, tb = _teeth(claim.driver), _teeth(claim.driven)
        if claim.kind == "fit":
            fits.append(
                f'<div class="toy" data-kind="fit" data-a="{ta}" data-b="{tb}">'
                f"{fallback}</div>"
            )
            continue
        dots = card.dial if (card.dial and claim.driven == face) else claim.den
        toys.append(
            f'<div class="toy" data-kind="ratio" data-a="{ta}" data-b="{tb}" '
            f'data-num="{claim.num}" data-den="{claim.den}" data-way="{claim.way}" '
            f'data-dots="{dots}">{fallback}</div>'
        )
    # Beside a gear row, the fit pictures stack in one column so the row
    # keeps most of the width.
    if machines and fits:
        toys.append(f'<div class="toy-stack">{"".join(fits)}</div>')
    else:
        toys.extend(fits)
    controls = ""
    if way and machines:
        controls = (
            '<div class="toy-controls" data-step="0.25">'
            '<button type="button" class="go once">Turn the knob a little</button>'
            '<button type="button" class="go reset">Start again</button>'
            "</div>"
        )
    elif machines or any(c is not None and c.kind == "ratio" for c in card.claims):
        controls = (
            '<div class="toy-controls">'
            '<button type="button" class="go once">Turn the knob once</button>'
            '<button type="button" class="go home">Turn until it is home</button>'
            '<button type="button" class="go reset">Start again</button>'
            '<span class="turns">Knob turns: <b>0</b></span>'
            "</div>"
        )
    return f'<div class="toys">{"".join(toys)}</div>{controls}'


def _claim_gears(build: Path, card: Challenge, claim: Claim) -> tuple[dict | None, dict | None]:
    """The two gears a claim is about, as the card's machine draws them:
    `32498.dat#2` is the second 36 in the model, which a clock with two
    hands calls the slow hand."""
    def copy(ref: str) -> int:
        return int(ref.partition("#")[2] or 1)

    for _name, data in card_machines(build, card):
        return tuple(
            next(
                (g for g in data["gears"]
                 if g["part"] == _gear_part(ref) and g["n"] == copy(ref)),
                None,
            )
            for ref in (claim.driver, claim.driven)
        )
    return None, None


def _claim_names(build: Path, card: Challenge, claim: Claim) -> tuple[str | None, str | None]:
    return tuple(g["role"] if g and g["role"] else None for g in _claim_gears(build, card, claim))


def way_sentences(build: Path, card: Challenge, claim: Claim) -> list[str]:
    """A "which way" answer says the direction and the even/odd count of
    pushes, never how far: how far is the next card's question. Pushes,
    not gears: two gears on one axle turn together and are not a push."""
    ta = ldrcheck.part_teeth(_gear_part(claim.driver))
    tb = ldrcheck.part_teeth(_gear_part(claim.driven))
    names = _claim_names(build, card, claim)
    a = names[0] or (f"{ta}-tooth gear" if ta else _gear_part(claim.driver))
    b = names[1] or (f"{tb}-tooth gear" if tb else _gear_part(claim.driven))
    way = "the other way" if claim.way == "reverse" else "the same way"
    out = [
        f"The {b} turns the other way from the {a}."
        if claim.way == "reverse"
        else f"The {b} turns the same way as the {a}."
    ]
    start, driven = _claim_gears(build, card, claim)
    if start and driven and start["wheel"]:
        n = driven["pushes"]
        word = "push" if n == 1 else "pushes"
        out.append(
            f"From the {a} to the {b} is {n} {word}. Each push turns the next "
            f"gear the other way. {'Odd' if n % 2 else 'Even'}, so {way}."
        )
    return out


def card_pages(build: Path, card: Challenge, start_shot: str, rel: str = "") -> list[str]:
    """Two pages per card: the question, then the answer. `start_shot` is
    already relative to the preview; `rel` leads from it to `build`."""
    said: list[str] = []
    face = next((c.driven for c in card.claims if c is not None), "")
    for claim in card.claims:
        if claim is None:
            continue
        if card.asks == "way" and claim.kind == "ratio":
            said.extend(way_sentences(build, card, claim))
        else:
            dial = card.dial if claim.driven == face else 0
            said.extend(claim_sentences(claim, dial, _claim_names(build, card, claim)))
    math_html = "".join(f"<li>{_esc(s)}</li>" for s in said)
    kind = card.kind.lower()
    if card.dial:
        picture = (
            f'<img class="qpic dial wiggle" src="{_esc(rel)}renders/dial-{card.dial}.svg" '
            f'alt="clock face with {card.dial} dots">'
        )
    elif start_shot:
        picture = f'<img class="qpic" src="{_esc(start_shot)}" alt="the clock">'
    else:
        picture = ""
    question = f"""
<section class="page challenge question kind-{kind}" data-card="{card.number}" data-next-label="See the answer" hidden>
  <header>
    <span class="badge card-kind">{_esc(card.kind)}</span>
    <h1>{_esc(card.goal)}</h1>
    <span class="qmark" aria-hidden="true">?</span>
  </header>
  <div class="qbody">
    <div class="qart">{picture}<div class="gear-strip">{_gear_figures(build, _strip_items(build, card), rel=rel)}</div></div>
    {_guess_html(card)}
  </div>
  <footer>
    <p class="check"><strong>Card {card.number}.</strong> {_esc(CARD_PROMPT.get(card.kind, ""))}</p>
    <div class="nav">
      <button type="button" class="back">Back</button>
      <button type="button" class="next">Next</button>
    </div>
  </footer>
</section>"""
    answer = f"""
<section class="page challenge answer-page kind-{kind}" data-card="{card.number}" hidden>
  <header>
    <span class="badge card-kind answer-badge">ANSWER</span>
    <h1 class="small">{_esc(card.goal)}</h1>
  </header>
  <p class="your-guess" data-card="{card.number}" data-key="{_esc(card.rung)}"></p>
  <div class="abody">
    <div class="play">{_toy_html(build, card, rel)}</div>
    <div class="explain">
      <h2>The math</h2>
      <ul>{math_html}</ul>
      <h2>What you see</h2>
      <p>{_esc(card.grownup)}</p>
    </div>
  </div>
  <footer>
    <p class="check"><strong>Answer {card.number}.</strong> Turn the real clock and check.</p>
    <div class="nav">
      <button type="button" class="back">Back</button>
      <button type="button" class="next">Next</button>
    </div>
  </footer>
</section>"""
    return [question, answer]


def story_pages(build: Path) -> list[str]:
    pages = []
    for sl in parse_story(build / "story.md"):
        if sl.has_art:
            # LeoCAD PNGs are transparent and drawn for a white page; on the
            # slide's dark background the black pegs and grey feet vanish.
            plate = " plate" if sl.is_render else ""
            art = (
                f'<img class="art{plate}" src="{_esc(sl.art)}" '
                f'alt="{_esc(sl.copy)}">'
            )
        else:
            art = '<div class="art placeholder"><p>art pending</p></div>'
        if sl.has_overlay:
            art += (
                f'<img class="peek" src="{_esc(sl.overlay)}" alt="" '
                f'aria-hidden="true">'
            )
        # Story slides carry no Back/Next: these pages get printed on paper.
        pages.append(
            f"""
<section class="page slide" data-slide="{sl.number}" hidden>
  <div class="scene">
    <div class="stage">{art}</div>
    <p class="tell">{_esc(sl.copy)}</p>
  </div>
  <footer><p class="check">{_esc(sl.who)}</p></footer>
</section>"""
        )
    return pages


def step_pages(build: Path, rel: str = "", part_label: str = "") -> list[str]:
    """One page per build step. `rel` leads from the preview to `build`;
    `part_label` names the part in a deck, next to the bin hint."""
    steps = parse_steps(build / "steps.md")
    screens = parse_screens(build / "screens.md")
    if len(steps) != len(screens):
        sys.exit(f"{build}: steps.md and screens.md length mismatch -- run pages.py check")
    pages = []
    for st, sc in zip(steps, screens):
        add_html = "".join(f"<li>{_esc(a)}</li>" for a in st.add) or "<li>(none)</li>"
        remove_html = ""
        if st.remove:
            things = [t.strip() for r in st.remove for t in r.split("|") if t.strip()]
            items = "".join(f"<li>{_esc(t)}</li>" for t in things)
            remove_html = f"<h2>Take off</h2>\n      <ul class=\"remove\">{items}</ul>\n      "
        img = ""
        if sc.has_png:
            img = (
                f'<img class="hero" src="{_esc(rel + sc.png)}" '
                f'alt="Step {st.number}: {_esc(st.title)}">'
            )
        else:
            img = (
                f'<div class="hero placeholder">'
                f'<p>{_esc(st.do or sc.copy or "Coding page")}</p></div>'
            )
        bin_text = f"{part_label} · {st.bin}" if part_label else st.bin
        pages.append(
            f"""
<section class="page" data-step="{st.number}" hidden>
  <header>
    <span class="badge">{st.number}</span>
    <h1>{_esc(st.title)}</h1>
    <span class="bin">{_esc(bin_text)}</span>
  </header>
  <div class="body">
    <aside>
      {remove_html}<h2>Add</h2>
      <ul>{add_html}</ul>
      <p class="copy">{_esc(sc.copy or st.do)}</p>
    </aside>
    {img}
  </div>
  <footer>
    <p class="check"><strong>Check:</strong> {_esc(st.check)}</p>
    <div class="nav">
      <button type="button" class="back">Back</button>
      <button type="button" class="next">Next</button>
    </div>
  </footer>
</section>"""
        )
    return pages


def card_section(build: Path, rel: str = "", met: set[str] | None = None) -> list[str]:
    """Meet the gears, then every card. The comic, when there is one,
    already played before the build. In a deck, `met` holds the gears
    earlier parts already introduced: a part that brings no new ones
    skips the meet page."""
    cards = parse_challenges(build / "challenges.md")
    write_dials(build, cards)
    start_shot = ""
    if (build / solution_png("model.ldr")).is_file():
        start_shot = rel + solution_png("model.ldr")
    pages = []
    gears = {part for part, _ in model_gears(build)}
    if cards and (met is None or not gears <= met):
        meet = meet_page(build, rel)
        if meet:
            pages.append(meet)
    if met is not None:
        met |= gears
    for card in cards:
        pages.extend(card_pages(build, card, start_shot, rel))
    return pages


def part_title_page(part: Part) -> str:
    return f"""
<section class="page part-title" data-part="{part.number}" hidden>
  <div class="part-card">
    <p class="part-no">Part {ROMAN.get(part.number, str(part.number))}</p>
    <h1>{_esc(part.title)}</h1>
  </div>
  <footer>
    <p class="check">The comic is done. Build it. Then the cards.</p>
    <div class="nav">
      <button type="button" class="back">Back</button>
      <button type="button" class="next">Next</button>
    </div>
  </footer>
</section>"""


def write_preview(build: Path) -> Path:
    parts = parse_parts(build / "parts.md")
    comic = gearcomic.parse_comic(build / "comic.md")
    # The comic replaced the old story slides. A build with no comic
    # still opens on story.md.
    pages = [] if comic.chapters else story_pages(build)
    by_part = {ch.part: ch for ch in comic.chapters}
    if parts:
        met: set[str] = set()
        for part in parts:
            chapter = by_part.get(part.number)
            if chapter:
                pages.extend(gearcomic.chapter_pages(comic, chapter))
            pages.append(part_title_page(part))
            folder, rel = build / part.folder, f"{part.folder}/"
            pages.extend(step_pages(folder, rel, f"Part {ROMAN.get(part.number, part.number)}"))
            pages.extend(card_section(folder, rel, met))
    else:
        pages.extend(step_pages(build))
        pages.extend(card_section(build))
    out = build / "preview.html"
    out.write_text(_html_doc(build.name, pages))
    print(f"wrote {out}")
    return out


def _html_doc(title: str, pages: list[str]) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_esc(title)} instructions</title>
<style>
  /* One instruction page is exactly the window. The picture is a 2000px
     PNG; without min-width: 0 the grid refuses to get narrower than that,
     the page overflows, and Chrome's zoom then grows the picture when you
     zoom out. Nothing here sets CSS zoom. Ctrl+/- stays the browser's own. */
  html, body {{ margin: 0; height: 100%; overflow: hidden; background: #fff;
    color: #111; font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; }}
  /* `display` on .page beats the browser's own rule for the hidden
     attribute, so the flipbook needs this or every page shows at once. */
  .page[hidden] {{ display: none; }}
  .page {{ height: 100vh; height: 100dvh; max-height: 100dvh; overflow: hidden;
    display: flex; flex-direction: column; padding: 16px 24px 12px;
    box-sizing: border-box; }}
  header, footer {{ flex: none; min-width: 0; }}
  header {{ display: flex; align-items: center; gap: 16px; }}
  .badge {{ background: #e31c3d; color: #fff; font-size: 28px; font-weight: 700;
    min-width: 56px; height: 56px; border-radius: 12px; display: flex;
    align-items: center; justify-content: center; }}
  h1 {{ font-size: clamp(18px, 2.6vh, 28px); margin: 0; flex: 1; min-width: 0; }}
  .bin {{ font-size: 16px; color: #444; }}
  .body {{ flex: 1 1 auto; min-height: 0; min-width: 0; overflow: hidden;
    display: grid; grid-template-columns: minmax(0, 280px) minmax(0, 1fr);
    gap: 24px; align-items: stretch; }}
  aside {{ background: #f4f4f4; border-radius: 12px; padding: 16px;
    min-width: 0; min-height: 0; overflow: auto; }}
  aside h2 {{ margin: 0 0 8px; font-size: 14px; text-transform: uppercase;
    letter-spacing: .06em; color: #666; }}
  aside ul {{ margin: 0; padding-left: 18px; }}
  .copy {{ margin-top: 16px; font-size: 18px; line-height: 1.35; }}
  .hero {{ min-width: 0; min-height: 0; width: 100%; height: 100%;
    object-fit: contain; object-position: center; background: #fff; }}
  .placeholder {{ min-height: 0; height: 100%; display: flex; align-items: center;
    justify-content: center; background: #f4f4f4; border-radius: 12px;
    font-size: 22px; padding: 24px; text-align: center; box-sizing: border-box; }}
  footer {{ display: flex; align-items: center; justify-content: space-between;
    gap: 16px; margin-top: 12px; }}
  .check {{ flex: 1; font-size: 16px; color: #333; min-width: 0; }}
  .slide {{ background: #06341f; color: #fff; cursor: pointer; }}
  .slide .scene {{ flex: 1 1 auto; display: flex; flex-direction: column;
    align-items: center; justify-content: center; gap: 20px;
    min-height: 0; min-width: 0; overflow: hidden; }}
  .slide .stage {{ position: relative; display: flex; flex: 1 1 auto;
    align-items: center; justify-content: center; min-height: 0; min-width: 0;
    max-width: 100%; }}
  .slide .art {{ display: block; max-width: 100%; max-height: 100%;
    width: auto; height: auto; object-fit: contain; border-radius: 16px; }}
  .slide .plate {{ background: #fff; padding: 12px; box-sizing: border-box; }}
  /* The cartoon chameleon leans in on the build slide to look at its own
     LEGO self. It must not cover the model, so it sits on the corner. */
  .slide .peek {{ position: absolute; right: -6%; bottom: -8%; width: 30%;
    max-width: 280px; }}
  .slide .tell {{ margin: 0; max-width: min(36ch, 92%); flex: 0 0 auto;
    text-align: center; font-size: clamp(22px, 4vh, 40px); line-height: 1.2;
    font-weight: 700; }}
  .slide .check {{ color: #9fd9b6; font-size: 16px; }}
  .slide footer {{ justify-content: flex-start; }}
  .dad {{ display: none; }}
  .answer {{ flex: none; max-height: 42%; overflow: auto; margin-top: 8px;
    background: #fff8e8; border-radius: 12px; padding: 12px 16px; }}
  .answer p {{ margin: 4px 0; }}
  .dial {{ max-width: 100%; max-height: 100%; width: auto; height: auto;
    object-fit: contain; justify-self: center; align-self: center; }}
  .card-kind {{ min-width: 110px; padding: 0 14px; font-size: 22px; background: #5e60ce; }}
  .answer ul {{ margin: 4px 0 8px; padding-left: 20px; }}
  .shots {{ display: flex; gap: 12px; flex-wrap: wrap; }}
  .shot {{ width: min(260px, 100%); height: auto; background: #fff; border-radius: 8px; }}
  .part-title {{ background: #fff8e8; }}
  .part-card {{ flex: 1 1 auto; display: flex; flex-direction: column; align-items: center;
    justify-content: center; gap: 12px; text-align: center; min-height: 0; }}
  .part-no {{ margin: 0; font-size: clamp(32px, 7vh, 72px); font-weight: 900; color: #e31c3d;
    letter-spacing: .04em; }}
  .part-card h1 {{ flex: none; font-size: clamp(28px, 6vh, 56px); max-width: 24ch; }}
  aside ul.remove {{ margin-bottom: 14px; color: #b3261e; }}
  @media print {{
    @page {{ size: landscape; margin: 10mm; }}
    html, body {{ background: #fff; overflow: visible; height: auto; }}
    /* On screen only one page is shown at a time; on paper print them all,
       one per sheet, and drop the buttons. */
    .page[hidden] {{ display: flex !important; }}
    .page {{ height: 100vh; max-height: none; overflow: hidden;
      page-break-after: always; break-after: page; }}
    .page:last-child {{ page-break-after: auto; break-after: auto; }}
    .nav {{ display: none !important; }}
    .dad {{ display: none !important; }}
    .answer {{ max-height: 2.2in; }}
    .slide {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
    .slide .art {{ max-height: 60vh; }}
  }}
  .nav button {{ font-size: 22px; padding: 12px 28px; border: 0; border-radius: 10px;
    background: #111; color: #fff; cursor: pointer; }}
  .nav button:disabled {{ background: #bbb; cursor: default; }}
  @media (max-width: 900px) {{
    .body {{ grid-template-columns: minmax(0, 1fr); }}
    aside {{ max-height: 28%; }}
  }}
{CARD_CSS}
{LESSON_CSS}
{gearcomic.COMIC_CSS}
</style>
</head>
<body>
{''.join(pages)}
<script>
{TOY_JS}
const pages = [...document.querySelectorAll('.page')];
let i = 0;
function show(n) {{
  i = Math.max(0, Math.min(n, pages.length - 1));
  pages.forEach((p, k) => p.hidden = k !== i);
  // Story slides have no buttons -- they are printed, not clicked.
  const back = pages[i].querySelector('.back');
  const next = pages[i].querySelector('.next');
  if (back) back.disabled = i === 0;
  if (next) {{
    next.disabled = i === pages.length - 1;
    next.textContent = i === pages.length - 1 ? 'Done' : (pages[i].dataset.nextLabel || 'Next');
  }}
  if (pages[i].classList.contains('spark')) {{
    pages[i].querySelectorAll('.beat').forEach(b => b.classList.remove('shown'));
  }}
  if (pages[i].classList.contains('answer-page')) {{ setupAnswer(pages[i]); showGuess(pages[i]); }}
}}
function advanceSpark() {{
  const page = pages[i];
  if (!page.classList.contains('spark')) return false;
  const beat = page.querySelector('.beat:not(.shown)');
  if (!beat) return false;
  beat.classList.add('shown');
  return true;
}}
document.body.addEventListener('click', e => {{
  if (e.target.classList.contains('next')) return advanceSpark() || show(i + 1);
  if (e.target.classList.contains('back')) return show(i - 1);
  if (pages[i].classList.contains('spark')) return advanceSpark() || show(i + 1);
  // Buttonless pages still need a way forward on screen.
  if (pages[i].classList.contains('slide')) show(i + 1);
}});
document.addEventListener('keydown', e => {{
  if (e.key === 'g' || e.key === 'G') {{
    document.body.classList.toggle('dad-on');
    return;
  }}
  if (e.key === 'ArrowRight' || e.key === ' ') {{ e.preventDefault(); advanceSpark() || show(i + 1); }}
  if (e.key === 'ArrowLeft') {{ e.preventDefault(); show(i - 1); }}
}});
show(0);
</script>
</body>
</html>
"""


STACKED_STYLE = """
  html, body { margin: 0; background: #fff; color: #111;
    font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; }
  @page { size: letter landscape; margin: 0; }
  .page {
    display: flex; flex-direction: column; box-sizing: border-box;
    width: 11in; height: 8.5in; padding: 0.32in 0.42in 0.28in;
    page-break-after: always; break-after: page; page-break-inside: avoid;
    overflow: hidden;
  }
  .page:last-child { page-break-after: auto; break-after: auto; }
  .page[hidden] { display: flex; }
  header { display: flex; align-items: center; gap: 16px; }
  .badge { background: #e31c3d; color: #fff; font-size: 28px; font-weight: 700;
    min-width: 56px; height: 56px; border-radius: 12px; display: flex;
    align-items: center; justify-content: center; }
  h1 { font-size: 28px; margin: 0; flex: 1; }
  .bin { font-size: 16px; color: #444; }
  .body { flex: 1; display: grid; grid-template-columns: 280px 1fr;
    gap: 24px; align-items: center; min-height: 0; }
  aside { background: #f4f4f4; border-radius: 12px; padding: 16px; }
  aside h2 { margin: 0 0 8px; font-size: 14px; text-transform: uppercase;
    letter-spacing: .06em; color: #666; }
  aside ul { margin: 0; padding-left: 18px; }
  .copy { margin-top: 16px; font-size: 18px; line-height: 1.35; }
  .hero { width: 100%; height: auto; max-height: 6.2in; object-fit: contain;
    background: #fff; }
  .placeholder { min-height: 3.2in; display: flex; align-items: center;
    justify-content: center; background: #f4f4f4; border-radius: 12px;
    font-size: 22px; padding: 24px; text-align: center; }
  footer { display: flex; align-items: center; justify-content: space-between;
    gap: 16px; margin-top: 12px; }
  .check { flex: 1; font-size: 16px; color: #333; }
  .nav { display: none !important; }
  .answer { flex: none; max-height: 2.4in; overflow: hidden; margin-top: 6px;
    background: #fff8e8; border-radius: 8px; padding: 8px 12px; font-size: 13px; }
  .answer ul { margin: 2px 0 6px; padding-left: 18px; }
  .shot { width: 1.6in; height: auto; }
  .dial { width: 3.2in; height: auto; justify-self: center; }
  .slide { background: #06341f; color: #fff;
    -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  .slide .scene { flex: 1; display: flex; flex-direction: column;
    align-items: center; justify-content: center; gap: 16px; min-height: 0; }
  .slide .stage { position: relative; display: inline-block; min-height: 0; }
  .slide .art { display: block; max-width: 100%; max-height: 5.3in;
    border-radius: 16px; }
  .slide .plate { background: #fff; padding: 12px; box-sizing: border-box; }
  .slide .peek { position: absolute; right: -6%; bottom: -8%; width: 30%;
    max-width: 280px; }
  .slide .tell { margin: 0; max-width: 22ch; text-align: center;
    font-size: 36px; line-height: 1.2; font-weight: 700; }
  .slide .check { color: #9fd9b6; font-size: 16px; }
  .slide footer { justify-content: flex-start; }
  .part-title { background: #fff8e8; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  .part-card { flex: 1; display: flex; flex-direction: column; align-items: center;
    justify-content: center; gap: 12px; text-align: center; }
  .part-no { margin: 0; font-size: 64px; font-weight: 900; color: #e31c3d; }
  .part-card h1 { flex: none; font-size: 48px; }
  aside ul.remove { margin-bottom: 14px; color: #b3261e; }
  .lesson { background: #fffdf6; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  .card-kind.lesson-badge { background: #8a6d1f; min-width: 120px; }
  .lesson-body { flex: 1; display: grid; grid-template-columns: 0.9fr 1.3fr;
    gap: 20px; align-items: stretch; min-height: 0; margin-top: 6px; }
  .lesson-who { background: #fff8e8; border-radius: 14px; padding: 12px 14px;
    display: flex; flex-direction: column; align-items: center; gap: 8px; }
  .lesson-cast { width: 1.6in; height: 1.6in; object-fit: cover; border-radius: 50%;
    background: #fff; border: 3px solid #e6cf8f; }
  .lesson-name { margin: 0; font-size: 20px; font-weight: 800; color: #8a6d1f; }
  .lesson-copy { margin: 0; font-size: 16px; line-height: 1.35; text-align: center; }
  .lesson-art { display: flex; align-items: center; justify-content: center;
    background: #fbfaf5; border-radius: 14px; padding: 10px; min-height: 0; }
  .lesson-svg { width: 100%; height: auto; max-height: 5.6in; }
"""


def _stacked_html(src: str) -> str:
    """Flipbook HTML -> one long booklet: every page visible, no Next/Back."""
    text = re.sub(
        r"<style>.*?</style>",
        "<style>\n" + STACKED_STYLE + "\n" + gearcomic.COMIC_CSS
        + "\n  .spark .beat { opacity: 1; scale: 1; }\n</style>",
        src,
        count=1,
        flags=re.S,
    )
    text = text.replace(" hidden>", ">")
    text = re.sub(
        r'<div class="nav">\s*'
        r'<button type="button" class="back">Back</button>\s*'
        r'<button type="button" class="next">Next</button>\s*'
        r"</div>",
        "",
        text,
    )
    text = re.sub(r"<script>.*?</script>", "", text, flags=re.S)
    return text


def _run_chrome_pdf(url: str, pdf_path: Path, timeout: float = 120) -> str:
    """Print URL to PDF. Chrome often hangs after writing (updater), so stop it."""
    pdf_path.unlink(missing_ok=True)
    log: list[str] = []
    with tempfile.TemporaryDirectory(prefix="spike-pdf-") as tmp:
        cmd = [
            str(CHROME),
            "--headless",
            "--disable-gpu",
            "--disable-software-rasterizer",
            "--disable-background-networking",
            "--disable-component-update",
            "--disable-sync",
            "--disable-extensions",
            "--no-first-run",
            "--no-default-browser-check",
            "--no-pdf-header-footer",
            "--mute-audio",
            "--allow-file-access-from-files",
            f"--user-data-dir={tmp}",
            f"--print-to-pdf={pdf_path}",
            url,
        ]
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            start_new_session=True,
        )

        def _read() -> None:
            if not proc.stdout:
                return
            for line in proc.stdout:
                log.append(line)

        threading.Thread(target=_read, daemon=True).start()
        deadline = time.time() + timeout
        last_size = -1
        stable = 0
        try:
            while time.time() < deadline:
                if any("bytes written to file" in line for line in log):
                    time.sleep(0.4)
                    break
                if pdf_path.is_file():
                    size = pdf_path.stat().st_size
                    if size > 1000 and size == last_size:
                        stable += 1
                        if stable >= 4:
                            break
                    else:
                        stable = 0
                    last_size = size
                if proc.poll() is not None:
                    break
                time.sleep(0.5)
            else:
                raise TimeoutError(f"Chrome did not finish {pdf_path} in {timeout:.0f}s")
        finally:
            # macOS answers EPERM, not ESRCH, when the group's only members
            # left are zombies -- Chrome already exited. Both mean "gone".
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except (ProcessLookupError, PermissionError):
                pass
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except (ProcessLookupError, PermissionError):
                    pass
                proc.wait(timeout=3)
    return "".join(log)


# Cloudflare Pages refuses a file over 25 MiB. A step hero is a 2000x1500
# PNG, and thirty of those blow the limit. The PDF flattens each one onto
# white (that's the paper) and writes a JPEG. The click-through keeps the
# PNGs.
PDF_JPEG_LONG = 1400
PDF_JPEG_QUALITY = 75
_IMG_SRC = re.compile(r'(<img\b[^>]*\bsrc=")([^"]+)(")')


def _shrink_for_pdf(html_text: str, build: Path, dest: Path) -> str:
    """Rewrite image srcs to smaller files living next to the booklet HTML."""
    try:
        from PIL import Image
    except ImportError:
        sys.exit(
            "Pillow is needed to shrink the PDF images.\n"
            "  python3 -m pip install -r requirements.txt"
        )
    cache: dict[tuple[str, bool], str] = {}

    def shrunk(src: str, flatten: bool) -> str:
        key = (src, flatten)
        if key in cache:
            return cache[key]
        path = (build / src).resolve()
        if not path.is_file():
            return src
        im = Image.open(path).convert("RGBA")
        if max(im.size) > PDF_JPEG_LONG:
            scale = PDF_JPEG_LONG / max(im.size)
            im = im.resize(
                (round(im.width * scale), round(im.height * scale)),
                Image.LANCZOS,
            )
        # The whole path, so a deck's part-1 and part-2 step-001 stay apart.
        stem = Path(src).with_suffix("").as_posix().replace("/", "-")
        if flatten:
            bg = Image.new("RGB", im.size, (255, 255, 255))
            bg.paste(im, mask=im.split()[-1])
            out = dest / f"{stem}.jpg"
            bg.save(
                out, "JPEG", quality=PDF_JPEG_QUALITY, optimize=True, progressive=True
            )
        else:
            out = dest / f"{stem}.png"
            im.save(out, "PNG", optimize=True)
        cache[key] = out.name
        return out.name

    def repl(match: re.Match[str]) -> str:
        src = match.group(2)
        if not src.lower().endswith(".png"):
            return match.group(0)
        blob = match.group(1) + match.group(3)
        # Heroes and plated renders sit on white paper. Story art and the
        # peek overlay keep their transparency, just smaller.
        flatten = "hero" in blob or "plate" in blob
        return f"{match.group(1)}{shrunk(src, flatten)}{match.group(3)}"

    return _IMG_SRC.sub(repl, html_text)


def write_pdf(build: Path) -> Path:
    """One landscape PDF page per instruction page, no Next/Back chrome."""
    preview = build / "preview.html"
    if not preview.is_file():
        write_preview(build)
    pdf_path = (build / "preview.pdf").resolve()
    if not CHROME.is_file():
        sys.exit(f"need Google Chrome at {CHROME} to write {pdf_path}")
    with tempfile.TemporaryDirectory(prefix="spike-book-") as tmp:
        dest = Path(tmp)
        booklet = _shrink_for_pdf(_stacked_html(preview.read_text()), build, dest)
        for src in re.findall(r'src="([^"]+\.svg)"', booklet):
            path = (build / src).resolve()
            if path.is_file():
                target = dest / src
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(path.read_bytes())
        stacked_path = dest / "booklet.html"
        stacked_path.write_text(booklet)
        log = _run_chrome_pdf(stacked_path.as_uri(), pdf_path, timeout=300)
    if not pdf_path.is_file() or pdf_path.stat().st_size < 1000:
        sys.stderr.write(log)
        sys.exit(f"Chrome failed to write {pdf_path}")
    mebibytes = pdf_path.stat().st_size / (1024 * 1024)
    print(f"wrote {pdf_path} ({mebibytes:.1f} MiB)")
    if mebibytes > 25:
        print(
            f"warning: {pdf_path.name} is over Cloudflare Pages' 25 MiB limit",
            file=sys.stderr,
        )
    return pdf_path


def _leocad_cmd(
    model: Path,
    png: Path,
    step: int,
    camera: str,
    highlight: bool,
    fade: bool = True,
) -> list[str]:
    cmd = [
        str(LEOCAD),
        str(model),
        "-i", str(png),
        "-w", str(RENDER_W),
        "-h", str(RENDER_H),
        "-f", str(step),
        "-t", str(step),
        "--line-width", LINE_WIDTH,
        "--aa-samples", AA_SAMPLES,
    ]
    # A step hero ghosts the history so the new piece stands out. A story
    # hero is the finished animal, so everything on it must be full colour.
    if fade:
        cmd.extend(["--fade-steps", "--fade-steps-color", FADE_COLOR])
    else:
        cmd.append("--no-fade-steps")
    if highlight:
        cmd.extend(["--highlight", "--highlight-color", HIGHLIGHT_COLOR])
    else:
        cmd.append("--no-highlight")
    cam = camera.strip()
    if cam in VIEWPOINTS:
        cmd.extend(["--viewpoint", cam])
    else:
        parts = cam.split()
        if len(parts) == 2:
            cmd.extend(["--camera-angles", parts[0], parts[1]])
        else:
            cmd.extend(["--camera-angles", "55", "225"])
    return cmd


def fit_hero(png: Path) -> None:
    """Trim the transparent margin and pad back out to one hero size.

    LeoCAD sizes every step's view to the finished model, so early steps
    render tiny and off-centre. The PNG is RGBA, so the drawn pixels are
    exactly the non-transparent ones and the trim is unambiguous."""
    try:
        from PIL import Image
    except ImportError:
        sys.exit(
            "Pillow is needed to fit the renders to the page.\n"
            "  python3 -m pip install -r requirements.txt"
        )
    im = Image.open(png).convert("RGBA")
    box = im.getbbox()
    if box is None:
        return
    im = im.crop(box)
    margin = int(HERO_MARGIN * max(im.size))
    w, h = im.width + 2 * margin, im.height + 2 * margin
    # Grow the short side so the result is exactly the hero aspect.
    if w * HERO_H < h * HERO_W:
        w = round(h * HERO_W / HERO_H)
    else:
        h = round(w * HERO_H / HERO_W)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.alpha_composite(im, ((w - im.width) // 2, (h - im.height) // 2))
    out.resize((HERO_W, HERO_H), Image.LANCZOS).save(png)


def _render_story(build: Path, model: Path, step: int) -> int:
    """Story slides that name a camera are LeoCAD shots of the model at
    `step`, so the "here is what you are making" page cannot drift."""
    failed = 0
    for sl in parse_story(build / "story.md"):
        if not (sl.is_render and sl.has_art):
            continue
        png = build / sl.art
        cmd = _leocad_cmd(model, png, step, sl.camera, highlight=False, fade=False)
        print(" ".join(cmd))
        before = png.stat().st_mtime if png.is_file() else 0
        result = subprocess.run(cmd, env=os.environ.copy(), capture_output=True, text=True)
        if (
            png.is_file()
            and png.stat().st_size > 1000
            and png.stat().st_mtime > before
        ):
            fit_hero(png)
            print(f"ok  slide {sl.number} -> {png.name}")
        else:
            print(result.stderr, file=sys.stderr)
            print(f"FAIL slide {sl.number} (exit {result.returncode})")
            failed += 1
    return failed


def render_deck(build: Path, parts: list[Part]) -> int:
    """Every part renders as its own build. The story's camera slide shows
    what part 1 builds: that is the picture he is about to copy."""
    failed = 0
    for part in parts:
        failed += render_build(build / part.folder)
    first = build / parts[0].folder
    screens = parse_screens(first / "screens.md")
    last = max((s.number for s in screens if s.has_png), default=1)
    failed += _render_story(build, first / "model.ldr", last)
    return 1 if failed else 0


def render_build(build: Path) -> int:
    if not LEOCAD.is_file():
        sys.exit(f"LeoCAD not found at {LEOCAD}")
    screens = parse_screens(build / "screens.md")
    model = build / "model.ldr"
    (build / "renders").mkdir(exist_ok=True)
    failed = 0
    env = os.environ.copy()
    for sc in screens:
        if not sc.has_png:
            print(f"skip step {sc.number} (no PNG)")
            continue
        png = build / sc.png
        cmd = _leocad_cmd(
            model, png, sc.number, sc.camera, sc.highlight.startswith("y")
        )
        print(" ".join(cmd))
        before = png.stat().st_mtime if png.is_file() else 0
        result = subprocess.run(cmd, env=env, capture_output=True, text=True)
        # LeoCAD on Mac prints pasteboard errors to stderr and often
        # exits non-zero even after writing a valid PNG. Trust the file,
        # not the exit code -- but the file must be *new*.
        if (
            png.is_file()
            and png.stat().st_size > 1000
            and png.stat().st_mtime > before
        ):
            fit_hero(png)
            print(f"ok  step {sc.number} -> {png.name}")
        else:
            print(result.stdout)
            print(result.stderr, file=sys.stderr)
            print(f"FAIL step {sc.number} (exit {result.returncode})")
            failed += 1
    max_step = max((s.number for s in screens if s.has_png), default=1)
    failed += _render_story(build, model, max_step)

    # Challenge solutions: the finished machine each card is checked
    # against, full colour, for the grown-up strip.
    cards = parse_challenges(build / "challenges.md")
    write_dials(build, cards)
    if cards:
        found = SOLUTION_CAMERA.search((build / "challenges.md").read_text())
        camera = found.group(1).strip() if found else "55 225"
        for name in card_solutions(cards):
            source = build / name
            png = build / solution_png(name)
            last, _ = count_ldr_steps(source)
            cmd = _leocad_cmd(
                source, png, max(last, 1), camera, highlight=False, fade=False
            )
            print(" ".join(cmd))
            before = png.stat().st_mtime if png.is_file() else 0
            result = subprocess.run(cmd, env=env, capture_output=True, text=True)
            if (
                png.is_file()
                and png.stat().st_size > 1000
                and png.stat().st_mtime > before
            ):
                fit_hero(png)
                print(f"ok  {name} -> {png.name}")
            else:
                print(result.stderr, file=sys.stderr)
                print(f"FAIL {name} (exit {result.returncode})")
                failed += 1

    # One picture of each gear on its own, face on, so the pages can say
    # "12 teeth" next to the real thing instead of asking him to count.
    for part, colour in all_gear_parts(build, cards).items():
        png = build / gear_png(part)
        with tempfile.TemporaryDirectory(prefix="spike-gear-") as tmp:
            one = Path(tmp) / "gear.ldr"
            one.write_text(f"0 gear\n1 {colour} 0 0 0 1 0 0 0 1 0 0 0 1 {part}\n0 STEP\n")
            cmd = _leocad_cmd(one, png, 1, "front", highlight=False, fade=False)
            before = png.stat().st_mtime if png.is_file() else 0
            result = subprocess.run(cmd, env=env, capture_output=True, text=True)
        if png.is_file() and png.stat().st_size > 1000 and png.stat().st_mtime > before:
            fit_hero(png)
            print(f"ok  {part} -> {png.name}")
        else:
            print(result.stderr, file=sys.stderr)
            print(f"FAIL {part} (exit {result.returncode})")
            failed += 1

    # Check views of the finished model, same default camera as before.
    checks = {
        "check-iso.png": ["--camera-angles", "55", "225"],
        "check-front.png": ["--viewpoint", "front"],
        "check-left.png": ["--viewpoint", "left"],
        "check-top.png": ["--viewpoint", "top"],
    }
    for name, cam in checks.items():
        png = build / "renders" / name
        cmd = [
            str(LEOCAD), str(model), "-i", str(png),
            "-w", str(RENDER_W), "-h", str(RENDER_H),
            "-f", str(max_step), "-t", str(max_step),
            "--line-width", LINE_WIDTH, "--aa-samples", AA_SAMPLES,
        ] + cam
        print(" ".join(cmd))
        before = png.stat().st_mtime if png.is_file() else 0
        result = subprocess.run(cmd, env=os.environ.copy(), capture_output=True, text=True)
        if (
            png.is_file()
            and png.stat().st_size > 1000
            and png.stat().st_mtime > before
        ):
            fit_hero(png)
            print(f"ok  {name}")
        else:
            print(result.stderr, file=sys.stderr)
            print(f"FAIL {name} (exit {result.returncode})")
            failed += 1
    return 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, help_ in (
        ("check", "three-way sync of 0 STEP, steps.md, screens.md, renders"),
        ("preview", "write preview.html from steps.md + screens.md"),
        ("pdf", "write preview.pdf: one landscape sheet per page, no Next/Back"),
        ("render", "LeoCAD export of each screens.md row"),
    ):
        p = sub.add_parser(name, help=help_)
        p.add_argument("build", type=Path)
    args = parser.parse_args()
    build = args.build
    if not build.is_absolute():
        build = (Path.cwd() / build).resolve()
    parts = parse_parts(build / "parts.md")
    if args.command == "check":
        return check_deck(build, parts) if parts else check_build(build)
    if args.command == "preview":
        write_preview(build)
        return 0
    if args.command == "pdf":
        write_pdf(build)
        return 0
    return render_deck(build, parts) if parts else render_build(build)


if __name__ == "__main__":
    sys.exit(main())
