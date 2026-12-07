#!/usr/bin/env python3
"""Paint the Spark Detectives gear comic. No words in the pictures.

Characters are cutouts from context/comic/. Gears, the mixer, the duck
and the clock are drawn here. Run from the repo root:

    python3 builds/gear-fractions/comic_art.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import talkart  # noqa: E402

OUT = ROOT / "builds" / "gear-fractions" / "renders" / "comic"
W, H = 1400, 900

INK = (27, 27, 31, 255)
WOOD = (196, 132, 74, 255)
WOOD_DARK = (122, 74, 36, 255)
WALL = (255, 236, 214, 255)
SKY = (186, 220, 245, 255)
PAPER = (255, 248, 236, 255)
CREAM = (255, 246, 220, 255)
ORANGE = (254, 138, 24, 255)
RED = (230, 57, 70, 255)
TEAL = (42, 157, 143, 255)
PURPLE = (155, 93, 229, 255)
TAN = (212, 167, 106, 255)
GREY = (163, 168, 173, 255)
BLACK = (43, 43, 43, 255)
WHITE = (255, 255, 255, 255)
YELLOW = (255, 214, 70, 255)
BLUE = (30, 102, 208, 255)
GREEN = (31, 122, 67, 255)


def _at(cx, cy, r, deg):
    a = math.radians(deg)
    return cx + r * math.sin(a), cy - r * math.cos(a)


def gear_points(cx, cy, teeth, r, phase=0.0):
    step = 360 / teeth
    pts = []
    for i in range(teeth):
        c = i * step + phase
        for rr, dd in ((r * 0.78, -0.34), (r, -0.16), (r, 0.16), (r * 0.78, 0.34)):
            pts.append(_at(cx, cy, rr, c + dd * step))
    return pts


def draw_gear(d, cx, cy, teeth, r, fill, phase=0.0, hi=None, hi_fill=ORANGE):
    d.polygon(gear_points(cx, cy, teeth, r, phase), fill=fill, outline=INK)
    if hi:
        # A wedge over the highlighted teeth, then the hub covers the middle.
        a0 = phase - 180 / teeth
        a1 = phase + (hi[1] - hi[0]) * (360 / teeth) - 180 / teeth
        box = (cx - r, cy - r, cx + r, cy + r)
        # pieslice is counter-clockwise from +x in PIL; convert from our
        # clockwise-from-top by mapping deg -> (deg - 90) and flipping.
        start = 90 - a1
        end = 90 - a0
        d.pieslice(box, start, end, fill=hi_fill)
        d.polygon(gear_points(cx, cy, teeth, r * 0.72, phase), fill=fill)
    hub = r * 0.28
    d.ellipse((cx - hub, cy - hub, cx + hub, cy + hub), fill=PAPER, outline=INK, width=3)
    hole = r * 0.08
    d.ellipse((cx - hole, cy - hole, cx + hole, cy + hole), fill=INK)


def arrow(d, cx, cy, r, cw, color, width=8):
    a0, a1 = (-50, 50) if cw else (50, -50)
    x0, y0 = _at(cx, cy, r, a0)
    x1, y1 = _at(cx, cy, r, a1)
    # Approximate the arc with short segments.
    pts = []
    steps = 18
    for i in range(steps + 1):
        deg = a0 + (a1 - a0) * i / steps
        pts.append(_at(cx, cy, r, deg))
    d.line(pts, fill=color, width=width, joint="curve")
    ang = math.radians(a1)
    s = 1 if cw else -1
    tx, ty = s * math.cos(ang), s * math.sin(ang)
    nx, ny = math.sin(ang), -math.cos(ang)
    tip = (x1 + tx * 16, y1 + ty * 16)
    left = (x1 + nx * 10, y1 + ny * 10)
    right = (x1 - nx * 10, y1 - ny * 10)
    d.polygon([tip, left, right], fill=color)


def push_dot(d, x, y):
    d.ellipse((x - 16, y - 16, x + 16, y + 16), fill=RED, outline=INK, width=2)


def room(floor=0.72):
    im = Image.new("RGBA", (W, H), WALL)
    d = ImageDraw.Draw(im)
    d.rectangle((0, int(H * floor), W, H), fill=WOOD)
    d.rectangle((0, int(H * floor), W, int(H * floor) + 14), fill=WOOD_DARK)
    # a window
    d.rounded_rectangle((40, 36, 280, 250), radius=16, fill=SKY, outline=WOOD_DARK, width=10)
    d.line((160, 46, 160, 240), fill=WOOD_DARK, width=8)
    d.line((50, 140, 270, 140), fill=WOOD_DARK, width=8)
    return im, d


def place(scene, cut, fx, scale):
    w, h = scene.size
    nh = max(1, int(h * scale))
    nw = max(1, int(cut.width * nh / cut.height))
    guy = cut.resize((nw, nh), Image.Resampling.LANCZOS)
    x = int(w * fx - nw / 2)
    x = max(8, min(x, w - nw - 8))
    y = max(8, h - nh - 6)
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse(
        (x + nw * 0.2, y + nh - 18, x + nw * 0.8, y + nh + 8),
        fill=(0, 0, 0, 60),
    )
    scene.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(5)))
    scene.paste(guy, (x, y), guy)
    return scene


def mixer(d, x, y, s=1.0):
    """A hand mixer, handle up, two beaters down. No words."""
    body = (x, y, x + int(150 * s), y + int(90 * s))
    d.rounded_rectangle(body, radius=int(20 * s), fill=(230, 230, 236, 255), outline=INK, width=4)
    # handle
    hx = x + int(75 * s)
    d.rounded_rectangle(
        (hx - int(14 * s), y - int(70 * s), hx + int(14 * s), y + int(16 * s)),
        radius=10, fill=BLUE, outline=INK, width=3,
    )
    d.ellipse(
        (hx - int(22 * s), y - int(96 * s), hx + int(22 * s), y - int(52 * s)),
        fill=GREEN, outline=INK, width=3,
    )
    for dx in (int(30 * s), int(110 * s)):
        bx = x + dx
        d.line((bx, y + int(80 * s), bx, y + int(170 * s)), fill=GREY, width=max(4, int(6 * s)))
        d.arc(
            (bx - int(22 * s), y + int(150 * s), bx + int(22 * s), y + int(200 * s)),
            200, 20, fill=GREY, width=max(3, int(4 * s)),
        )


def duck(d, x, y):
    d.ellipse((x, y, x + 220, y + 140), fill=YELLOW, outline=INK, width=4)
    d.ellipse((x + 150, y - 50, x + 250, y + 60), fill=YELLOW, outline=INK, width=4)
    d.polygon([(x + 230, y - 10), (x + 300, y + 10), (x + 230, y + 28)], fill=ORANGE, outline=INK)
    d.ellipse((x + 190, y - 30, x + 214, y - 6), fill=WHITE, outline=INK, width=2)
    d.ellipse((x + 198, y - 22, x + 208, y - 12), fill=INK)
    # wind-up key
    d.line((x + 40, y + 70, x - 30, y + 30), fill=GREY, width=8)
    d.ellipse((x - 48, y + 8, x - 12, y + 44), fill=GREY, outline=INK, width=3)


def wall_clock(d, cx, cy, r=150):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=CREAM, outline=WOOD_DARK, width=12)
    d.ellipse((cx - r + 16, cy - r + 16, cx + r - 16, cy + r - 16), fill=WHITE, outline=INK, width=3)
    # two hands, no numbers
    d.line((cx, cy, cx, cy - r + 40), fill=BLUE, width=8)
    d.line((cx, cy, cx + r - 55, cy + 10), fill=RED, width=6)
    d.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), fill=INK)


def face(d, cx, cy, r, arm_deg):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=CREAM, outline=(230, 207, 143, 255), width=6)
    hx, hy = _at(cx, cy, r - 16, 180)
    d.ellipse((hx - 10, hy - 10, hx + 10, hy + 10), fill=ORANGE, outline=WOOD_DARK, width=2)
    x, y = _at(cx, cy, r - 28, arm_deg)
    d.line((cx, cy, x, y), fill=BLUE, width=8)
    d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=WHITE, outline=INK, width=2)
    d.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), fill=INK)


def save(scene, name):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / name
    scene.convert("RGB").save(path, "PNG", optimize=True)
    print(path.relative_to(ROOT))


def main() -> int:
    cuts = {name: talkart._trim(talkart.cutout(name)) for name in (
        "coco-explain", "coco-point", "pip-oops", "pip-cheer", "pip-magnify",
        "sully-notice", "sully-puzzled", "tika-ask", "tika-write",
    )}

    # --- chapter 1 ---
    im, d = room()
    mixer(d, 430, 250, 1.6)
    place(im, cuts["pip-oops"], 0.18, 0.62)
    place(im, cuts["sully-puzzled"], 0.84, 0.62)
    save(im, "c1-splash.png")

    im, d = room()
    mixer(d, 360, 160, 1.05)
    draw_gear(d, 250, 300, 12, 64, BLACK, 0)
    draw_gear(d, 430, 300, 22, 100, BLACK, 8)
    push_dot(d, 340, 300)
    place(im, cuts["sully-notice"], 0.14, 0.5)
    place(im, cuts["coco-explain"], 0.86, 0.55)
    save(im, "c1-why.png")

    im, d = room(0.78)
    draw_gear(d, 430, 380, 12, 90, BLACK, 0)
    draw_gear(d, 680, 380, 24, 140, BLACK, 7.5)
    push_dot(d, 545, 380)
    place(im, cuts["pip-oops"], 0.12, 0.48)
    place(im, cuts["coco-point"], 0.88, 0.52)
    save(im, "c1-touch.png")

    im, d = room()
    mixer(d, 360, 200, 1.35)
    arrow(d, 500, 250, 70, True, TEAL, 10)
    arrow(d, 430, 470, 50, False, PURPLE, 10)
    arrow(d, 620, 470, 50, False, PURPLE, 10)
    place(im, cuts["coco-explain"], 0.12, 0.5)
    place(im, cuts["sully-notice"], 0.88, 0.5)
    save(im, "c1-other.png")

    im, d = room(0.8)
    draw_gear(d, 280, 400, 12, 80, BLACK, 0)
    draw_gear(d, 620, 390, 18, 170, BLACK, 0, hi=(0, 6), hi_fill=(244, 162, 97, 255))
    # two more bites, drawn as colored arcs on the rim
    for start, col in ((120, (233, 196, 106, 255)), (240, (42, 157, 143, 255))):
        d.arc((450, 220, 790, 560), start - 50, start + 50, fill=col, width=22)
    push_dot(d, 390, 400)
    place(im, cuts["coco-explain"], 0.12, 0.48)
    place(im, cuts["tika-write"], 0.88, 0.48)
    save(im, "c1-count.png")

    im, d = room(0.82)
    for i, ang in enumerate((180 + 120, 180 + 240, 180)):
        face(d, 260 + i * 280, 360, 110, ang)
    place(im, cuts["sully-notice"], 0.1, 0.42)
    place(im, cuts["tika-ask"], 0.9, 0.42)
    save(im, "c1-home.png")

    # --- chapter 2 ---
    im, d = room()
    duck(d, 520, 300)
    place(im, cuts["pip-cheer"], 0.18, 0.66)
    place(im, cuts["sully-notice"], 0.84, 0.62)
    save(im, "c2-splash.png")

    im, d = room(0.84)
    specs = [(12, 62, BLACK), (16, 78, TAN), (18, 90, GREY), (22, 110, BLACK)]
    x = 160
    centers = []
    for teeth, r, fill in specs:
        centers.append((x + r, 400, teeth, r, fill))
        x += 2 * r + 36
    for cx, cy, teeth, r, fill in centers:
        draw_gear(d, cx, cy, teeth, r, fill, hi=(0, max(3, teeth // 4)), hi_fill=ORANGE)
    for i in range(3):
        a, b = centers[i], centers[i + 1]
        push_dot(d, (a[0] + a[3] + b[0] - b[3]) / 2, 400)
    place(im, cuts["pip-oops"], 0.08, 0.4)
    place(im, cuts["coco-point"], 0.92, 0.42)
    save(im, "c2-row.png")

    im, d = room(0.84)
    x = 160
    centers = []
    for teeth, r, fill in specs:
        centers.append((x + r, 400, teeth, r, fill))
        x += 2 * r + 36
    for cx, cy, teeth, r, fill in centers:
        draw_gear(d, cx, cy, teeth, r, fill)
    # home mark on the last gear
    lx, ly, _, lr, _ = centers[-1]
    hx, hy = _at(lx, ly, lr * 0.55, 180)
    d.ellipse((hx - 12, hy - 12, hx + 12, hy + 12), fill=ORANGE, outline=INK, width=2)
    place(im, cuts["sully-notice"], 0.08, 0.4)
    place(im, cuts["tika-ask"], 0.92, 0.4)
    save(im, "c2-still.png")

    im, d = room(0.82)
    draw_gear(d, 380, 400, 16, 100, TAN, hi=(0, 16), hi_fill=ORANGE)
    draw_gear(d, 680, 390, 22, 160, BLACK, 8, hi=(0, 10), hi_fill=ORANGE)
    push_dot(d, 530, 395)
    place(im, cuts["tika-write"], 0.1, 0.42)
    place(im, cuts["coco-explain"], 0.9, 0.46)
    save(im, "c2-tan.png")

    im, d = room(0.8)
    face(d, 460, 360, 180, 180)
    # five faint loops: the arm went around five times
    for k in range(5):
        rr = 40 + k * 18
        d.arc((460 - rr, 360 - rr, 460 + rr, 360 + rr), 200, 120, fill=TEAL, width=4)
    place(im, cuts["coco-explain"], 0.1, 0.42)
    place(im, cuts["sully-notice"], 0.9, 0.42)
    save(im, "c2-nine.png")

    # --- chapter 3 ---
    im, d = room(0.86)
    wall_clock(d, 620, 300, 170)
    place(im, cuts["sully-notice"], 0.16, 0.5)
    place(im, cuts["pip-magnify"], 0.86, 0.55)
    save(im, "c3-splash.png")

    im, d = room(0.86)
    draw_gear(d, 520, 230, 22, 120, BLACK)
    draw_gear(d, 520, 520, 12, 70, BLACK)
    d.line((520, 230, 520, 520), fill=GREY, width=8)
    # dashed look: white gaps
    for y in range(250, 500, 28):
        d.line((520, y, 520, y + 12), fill=WALL, width=10)
    draw_gear(d, 820, 520, 22, 130, BLACK, 8)
    push_dot(d, 660, 520)
    place(im, cuts["coco-point"], 0.1, 0.42)
    place(im, cuts["tika-ask"], 0.9, 0.4)
    save(im, "c3-stuck.png")

    im, d = room(0.84)
    draw_gear(d, 250, 380, 12, 70, BLACK)
    arrow(d, 250, 380, 100, True, TEAL)
    draw_gear(d, 520, 300, 20, 100, BLACK, 9)
    arrow(d, 520, 300, 130, False, PURPLE)
    draw_gear(d, 860, 420, 20, 110, BLACK, 9)
    arrow(d, 860, 420, 140, True, TEAL)
    d.line((520, 300, 520, 560), fill=GREY, width=6)
    draw_gear(d, 520, 560, 12, 50, BLACK)
    push_dot(d, 360, 340)
    push_dot(d, 680, 480)
    place(im, cuts["pip-magnify"], 0.08, 0.38)
    place(im, cuts["sully-notice"], 0.92, 0.4)
    save(im, "c3-ways.png")

    im, d = room(0.84)
    face(d, 400, 380, 140, 180 + 120)
    face(d, 820, 380, 140, 180 + 40)
    place(im, cuts["coco-explain"], 0.1, 0.4)
    place(im, cuts["tika-write"], 0.9, 0.4)
    save(im, "c3-third.png")

    im, d = room(0.84)
    face(d, 640, 380, 200, 180)
    for k in range(9):
        x, y = _at(640, 380, 176, 180 + k * 40)
        d.ellipse((x - 6, y - 6, x + 6, y + 6), fill=TEAL if k == 0 else (180, 180, 180, 255))
    place(im, cuts["sully-notice"], 0.1, 0.4)
    place(im, cuts["coco-explain"], 0.9, 0.42)
    save(im, "c3-ninth.png")

    # Rule-page portrait: Tika on paper, so the PDF does not need context/.
    im = Image.new("RGBA", (700, 900), PAPER)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((40, 40, 660, 860), radius=24, fill=(255, 252, 240, 255), outline=INK, width=6)
    place(im, cuts["tika-write"], 0.5, 0.86)
    save(im, "pose-tika.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
