"""Spark Detectives comic track for a math build.

`comic.md` uses the same `=== kind` shape as a Snap deck, with only the
kinds a gear chapter needs: splash, comic, talk, stop, reveal, rule.
`pages.py` plays each chapter before that part's build steps.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass, field
from pathlib import Path

CHAPTER_RE = re.compile(r"^## Chapter (\d+) -- (.+?)\s*$")
SLIDE_RE = re.compile(r"^=== ([a-z]+)\s*$")
FIELD_RE = re.compile(r"^([a-z][a-z-]*):\s?(.*)$")
BUBBLE_RE = re.compile(r"^(\w+)(?:\s*@(\w+))?:\s*(.+)$")

CAST = {"Coco", "Pip", "Tika", "Sully"}
POSITIONS = {"tl", "tc", "tr", "bl", "bc", "br"}
CAST_COLOR = {
    "Coco": "#7b4fb5",
    "Pip": "#3a8d2f",
    "Tika": "#d9730d",
    "Sully": "#2f6db3",
}
KINDS = {
    "splash": {"art", "say", "title"},
    "comic": {"panel", "caption", "bubble"},
    "talk": {"layout", "box", "bubble", "caption"},
    "stop": {"ask"},
    "reveal": {"art", "bubble"},
    "rule": {"rule", "pose", "bubble"},
}
COMMON = {"dad", "watch", "reason", "say"}
POSES = {"tika-write": "renders/comic/pose-tika.png"}


def esc(s: str) -> str:
    return html.escape(s, quote=True)


@dataclass
class Bubble:
    who: str
    pos: str
    text: str


@dataclass
class Panel:
    art: str
    captions: list[str] = field(default_factory=list)
    bubbles: list[Bubble] = field(default_factory=list)


@dataclass
class Slide:
    kind: str
    line: int
    fields: dict[str, str] = field(default_factory=dict)
    panels: list[Panel] = field(default_factory=list)
    bubbles: list[Bubble] = field(default_factory=list)


@dataclass
class Chapter:
    number: int
    title: str
    line: int
    part: int = 0
    slides: list[Slide] = field(default_factory=list)


@dataclass
class Comic:
    series: str = ""
    module: str = ""
    chapters: list[Chapter] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)


def _bubble(text: str, line: int, problems: list[str]) -> Bubble | None:
    m = BUBBLE_RE.match(text)
    if not m:
        problems.append(f"comic.md:{line}: bubble needs 'Who: words', got {text!r}")
        return None
    who, pos, words = m.group(1), m.group(2) or "", m.group(3).strip()
    if who not in CAST:
        problems.append(f"comic.md:{line}: {who!r} is not in the cast")
    if pos and pos not in POSITIONS:
        problems.append(f"comic.md:{line}: @{pos} is not a bubble spot")
    return Bubble(who, pos, words)


def parse_comic(path: Path) -> Comic:
    comic = Comic()
    if not path.is_file():
        return comic
    chapter: Chapter | None = None
    slide: Slide | None = None
    last = None
    for n, raw in enumerate(path.read_text().splitlines(), 1):
        if not raw.strip() or raw.startswith(">"):
            last = None
            continue
        if chapter is None and raw.startswith("# "):
            continue
        m = CHAPTER_RE.match(raw)
        if m:
            chapter = Chapter(int(m.group(1)), m.group(2).strip(), n)
            comic.chapters.append(chapter)
            slide, last = None, None
            continue
        if chapter is None:
            fm = FIELD_RE.match(raw)
            if fm and fm.group(1) in ("series", "module"):
                setattr(comic, fm.group(1), fm.group(2).strip())
            continue
        if raw[:1] in (" ", "\t"):
            if last:
                last(raw.strip())
            else:
                comic.problems.append(f"comic.md:{n}: indented line with nothing to continue")
            continue
        sm = SLIDE_RE.match(raw)
        if sm:
            kind = sm.group(1)
            if kind not in KINDS:
                comic.problems.append(f"comic.md:{n}: unknown slide kind {kind!r}")
            slide = Slide(kind, n)
            chapter.slides.append(slide)
            last = None
            continue
        fm = FIELD_RE.match(raw)
        if not fm:
            continue
        key, val = fm.group(1), fm.group(2).strip()
        if slide is None:
            if key == "part" and val.isdigit():
                chapter.part = int(val)
                last = None
            else:
                comic.problems.append(f"comic.md:{n}: {key}: before the first slide")
            continue
        if key not in COMMON | KINDS.get(slide.kind, set()):
            comic.problems.append(f"comic.md:{n}: {key}: does not belong on a {slide.kind} slide")
            last = None
            continue
        if key in ("panel", "box"):
            slide.panels.append(Panel(val))
            last = None
            continue
        if key == "caption":
            if not slide.panels:
                comic.problems.append(f"comic.md:{n}: caption before a panel")
                continue
            slide.panels[-1].captions.append(val)
            last = lambda t, p=slide.panels[-1]: p.captions.__setitem__(-1, p.captions[-1] + " " + t)
            continue
        if key == "bubble":
            bub = _bubble(val, n, comic.problems)
            if not bub:
                continue
            if slide.kind in ("comic", "talk"):
                if not slide.panels:
                    comic.problems.append(f"comic.md:{n}: bubble before a panel")
                    continue
                slide.panels[-1].bubbles.append(bub)
            else:
                slide.bubbles.append(bub)
            last = lambda t, b=bub: setattr(b, "text", b.text + " " + t)
            continue
        slide.fields[key] = val
        last = lambda t, s=slide, k=key: s.fields.__setitem__(k, s.fields[k] + " " + t)
    return comic


def check_comic(build: Path, comic: Comic, part_numbers: list[int]) -> list[str]:
    problems = list(comic.problems)
    if not (build / "comic.md").is_file():
        return problems
    if not comic.chapters:
        problems.append("comic.md: no chapters")
        return problems
    nums = [c.number for c in comic.chapters]
    if nums != list(range(1, len(nums) + 1)):
        problems.append(f"comic.md: chapters must be 1..N, got {nums}")
    seen: set[int] = set()
    named: set[str] = set()
    for ch in comic.chapters:
        if not ch.slides:
            problems.append(f"chapter {ch.number}: no slides")
        if ch.part not in part_numbers:
            problems.append(f"chapter {ch.number}: part {ch.part} is not in parts.md")
        elif ch.part in seen:
            problems.append(f"chapter {ch.number}: part {ch.part} already has a chapter")
        seen.add(ch.part)
        prev = ""
        for sl in ch.slides:
            where = f"comic.md:{sl.line}"
            if not sl.fields.get("dad", "").strip():
                problems.append(f"{where}: needs dad:")
            if sl.kind == "reveal" and prev != "stop":
                problems.append(f"{where}: a reveal needs a stop on the page before it")
            if sl.kind == "stop" and not sl.fields.get("ask", "").strip():
                problems.append(f"{where}: a stop needs ask:")
            if sl.kind == "rule" and not sl.fields.get("rule", "").strip():
                problems.append(f"{where}: a rule needs rule:")
            arts = []
            if sl.kind in ("splash", "reveal"):
                arts.append(sl.fields.get("art", ""))
            arts.extend(p.art for p in sl.panels)
            if sl.kind == "rule":
                pose = sl.fields.get("pose", "")
                if pose not in POSES:
                    problems.append(f"{where}: pose {pose!r} has no painted picture")
                else:
                    arts.append(POSES[pose])
            if sl.kind in ("splash", "comic", "talk", "reveal") and not any(arts):
                problems.append(f"{where}: needs a picture")
            for art in arts:
                if not art:
                    problems.append(f"{where}: empty picture")
                    continue
                named.add(art)
                if not (build / art).is_file():
                    problems.append(f"{where}: missing {art}")
            prev = sl.kind
    for part in part_numbers:
        if part not in seen:
            problems.append(f"parts.md part {part} has no comic chapter")
    folder = build / "renders" / "comic"
    if folder.is_dir():
        on_disk = {f"renders/comic/{p.name}" for p in folder.glob("*.png")}
        extra = sorted(on_disk - named)
        if extra:
            problems.append(f"renders/comic has unlisted art: {extra}")
    return problems


def _bub(b: Bubble, n: int) -> str:
    pos = f" at-{b.pos}" if b.pos else ""
    return (
        f'<div class="bub beat{pos}" data-b="{n}" style="--who:{CAST_COLOR.get(b.who, "#333")}">'
        f'<span class="who">{esc(b.who)}</span>{esc(b.text)}</div>'
    )


def _assign_pos(bubbles: list[Bubble]) -> list[Bubble]:
    spots = ("tr", "bl", "br", "tl")
    out = []
    for i, b in enumerate(bubbles):
        out.append(b if b.pos else Bubble(b.who, spots[i % 4], b.text))
    return out


def _dad(sl: Slide) -> str:
    bits = []
    for lab, key in (("Do", "dad"), ("Watch for", "watch"), ("The real reason", "reason")):
        val = sl.fields.get(key, "").strip()
        if val:
            bits.append(f"<div><b>{lab}</b> {esc(val)}</div>")
    return f'<aside class="dad">{"".join(bits)}</aside>'


def _footer(note: str) -> str:
    return (
        "<footer>"
        f'<p class="check">{esc(note)}</p>'
        '<div class="nav"><button type="button" class="back">Back</button>'
        '<button type="button" class="next">Next</button></div></footer>'
    )


def _img(src: str) -> str:
    return f'<img class="fill plate" src="{esc(src)}" alt="">'


def chapter_pages(comic: Comic, chapter: Chapter) -> list[str]:
    pages = []
    roman = {1: "I", 2: "II", 3: "III"}.get(chapter.part, str(chapter.part))
    for sl in chapter.slides:
        head = (
            f'<header class="ctop"><span class="ctag">PART {roman}</span>'
            f'<span class="cchap">{esc(chapter.title)}</span></header>'
        )
        body = ""
        note = "Click for the next line."
        if sl.kind == "splash":
            title = sl.fields.get("title") or chapter.title
            body = (
                f'<div class="panel splash">{_img(sl.fields.get("art", ""))}</div>'
                f'<div class="splash-title"><small>{esc(comic.series)}</small>{esc(title)}</div>'
                f'<p class="csay">{esc(sl.fields.get("say", ""))}</p>'
            )
            note = sl.fields.get("say", "") or note
        elif sl.kind in ("comic", "reveal", "talk"):
            panels = sl.panels or [Panel(sl.fields.get("art", ""), bubbles=sl.bubbles)]
            cells = []
            n = 1
            for p in panels:
                caps = "".join(f'<div class="cap">{esc(c)}</div>' for c in p.captions)
                bubs = "".join(_bub(b, n + i) for i, b in enumerate(_assign_pos(p.bubbles)))
                n += len(p.bubbles)
                cells.append(f'<div class="panel">{_img(p.art)}{caps}<div class="boxbubs">{bubs}</div></div>')
            lay = sl.fields.get("layout", "splash")
            body = f'<div class="talk lay-{esc(lay)}">{"".join(cells)}</div>'
        elif sl.kind == "stop":
            ask = sl.fields.get("ask", "")
            body = (
                '<div class="stop-sign">'
                '<div class="oct">STOP</div>'
                f'<p class="stop-ask">{esc(ask)}</p>'
                '<p class="stop-wait">Say it. Then turn the page.</p>'
                "</div>"
            )
            note = "Wait until he says it."
        elif sl.kind == "rule":
            pose = POSES.get(sl.fields.get("pose", ""), "")
            bubs = "".join(_bub(b, i) for i, b in enumerate(sl.bubbles, 1))
            body = (
                '<div class="rule">'
                f'<div class="panel pose">{_img(pose)}</div>'
                '<div class="notebook">'
                '<p class="rule-kicker">Case notes</p>'
                f'<p class="rule-text">{esc(sl.fields.get("rule", ""))}</p>'
                f"{bubs}</div></div>"
            )
            note = "He says the rule. Then build."
        pages.append(
            f"""
<section class="page spark k-{sl.kind}" data-chapter="{chapter.number}" hidden>
  <div class="cstage">
    {head}
    <div class="cbody">{body}</div>
  </div>
  {_dad(sl)}
  {_footer(note)}
</section>"""
        )
    return pages


COMIC_CSS = """
  .page.spark { background: #fdeccd; color: #1b1b1f;
    font-family: "Chalkboard SE", "Comic Sans MS", "Comic Neue", cursive; }
  .spark .cstage { flex: 1 1 auto; min-height: 0; display: flex; flex-direction: column;
    container-type: size; position: relative; }
  .spark .ctop { flex: none; display: flex; align-items: center; gap: 12px; margin-bottom: 8px; }
  .spark .ctag { font-family: Impact, sans-serif; font-size: 22px; letter-spacing: .08em; color: #fff;
    background: #d62828; padding: 4px 14px; border: 3px solid #1b1b1f; border-radius: 10px;
    transform: rotate(-2deg); }
  .spark .cchap { font-family: Impact, sans-serif; font-size: 26px; letter-spacing: .04em; color: #7a6440; }
  .spark .cbody { flex: 1 1 auto; min-height: 0; position: relative; }
  .spark.k-splash .panel { bottom: 76px; }
  .spark .panel { position: absolute; inset: 0; border: 4px solid #1b1b1f; border-radius: 14px;
    overflow: hidden; background: #fff; box-shadow: 6px 6px 0 rgba(0,0,0,.12); }
  .spark .panel img.fill { width: 100%; height: 100%; object-fit: contain; object-position: center;
    background: #fff4e0; display: block; }
  .spark .cap { position: absolute; top: 10px; left: 10px; max-width: 46%; background: #ffe680;
    border: 3px solid #1b1b1f; padding: 6px 10px; font-weight: 700; font-size: 18px; z-index: 2; }
  .spark .bub { background: #fff; border: 3px solid #1b1b1f; border-radius: 16px; padding: 8px 12px;
    font-weight: 700; line-height: 1.2; box-shadow: 3px 3px 0 rgba(0,0,0,.12); }
  .spark .bub .who { display: block; font-family: Impact, sans-serif; font-weight: 400;
    letter-spacing: .06em; color: var(--who); font-size: .85em; }
  .spark .beat { opacity: 0; scale: .85; }
  .spark .beat.shown { opacity: 1; scale: 1; }
  .spark .boxbubs { position: absolute; inset: 0; z-index: 2; }
  .spark .boxbubs .bub { position: absolute; max-width: 32%; font-size: clamp(18px, 2.6vh, 26px); }
  .spark .at-tl { top: 4%; left: 2%; } .spark .at-tc { top: 4%; left: 34%; }
  .spark .at-tr { top: 4%; right: 2%; }
  /* Above the crew, who stand on the floor. */
  .spark .at-bl { bottom: 42%; left: 2%; } .spark .at-bc { bottom: 42%; left: 34%; }
  .spark .at-br { bottom: 42%; right: 2%; }
  .spark .talk.lay-spread, .spark .talk.lay-strip { display: grid; grid-template-columns: 1fr 1fr;
    gap: 12px; position: absolute; inset: 0; }
  .spark .talk.lay-spread .panel, .spark .talk.lay-strip .panel { position: relative; }
  .spark .talk.lay-splash { position: absolute; inset: 0; }
  .spark .csay { position: absolute; left: 4%; right: 4%; bottom: 12px; margin: 0; text-align: center;
    font-weight: 800; font-size: clamp(20px, 3.2vh, 32px); z-index: 3;
    background: rgba(255,255,255,.9); border-radius: 12px; padding: 6px 10px; }
  .spark .splash-title { position: absolute; left: 16px; top: 8px; z-index: 3; background: #ffe14d;
    border: 4px solid #1b1b1f; padding: 6px 16px; font-family: Impact, sans-serif; font-size: 32px;
    transform: rotate(-2deg); }
  .spark .splash-title small { display: block; font-size: 14px; color: #b3261e; letter-spacing: .08em; }
  .spark.k-stop .cbody { display: flex; align-items: center; justify-content: center; }
  .spark .stop-sign { text-align: center; }
  .spark .oct { width: min(34vh, 240px); aspect-ratio: 1; margin: 0 auto 18px; background: #e10600;
    color: #fff; display: flex; align-items: center; justify-content: center;
    font-family: Impact, sans-serif; font-size: 64px; letter-spacing: .12em;
    clip-path: polygon(30% 0, 70% 0, 100% 30%, 100% 70%, 70% 100%, 30% 100%, 0 70%, 0 30%);
    filter: drop-shadow(0 0 0 8px #fff); }
  .spark .stop-ask { font-size: clamp(22px, 4vh, 36px); font-weight: 800; max-width: 22ch; margin: 12px auto; }
  .spark .stop-wait { margin: 0; color: #8a6d1f; font-weight: 800; font-size: 20px; }
  .spark .rule { position: absolute; inset: 0; display: grid; grid-template-columns: 0.7fr 1.3fr; gap: 16px; }
  .spark .rule .panel { position: relative; }
  .spark .notebook { background: repeating-linear-gradient(#fffef6 0 28px, #d5e4f7 28px 30px);
    border: 4px solid #1b1b1f; border-radius: 14px; padding: 18px 18px 18px 36px; position: relative;
    display: flex; flex-direction: column; justify-content: center; gap: 12px; }
  .spark .notebook::before { content: ""; position: absolute; left: 22px; top: 0; bottom: 0; width: 2px; background: #e57373; }
  .spark .rule-kicker { margin: 0; font-family: Impact, sans-serif; letter-spacing: .08em; color: #7a6440; font-size: 18px; }
  .spark .rule-text { margin: 0; font-size: clamp(20px, 3.4vh, 32px); font-weight: 800; }
  .spark .notebook .bub { position: relative; max-width: none; }
  body.dad-on .spark .dad { display: block; position: absolute; left: 24px; right: 24px; bottom: 78px;
    background: #fff8e8; border: 3px solid #1b1b1f; border-radius: 12px; padding: 10px 14px; z-index: 6;
    font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; font-size: 16px; max-height: 30%; overflow: auto; }
  .spark .dad b { display: block; font-size: 12px; letter-spacing: .06em; text-transform: uppercase; color: #8a6d1f; }
  @media print {
    .spark { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
    .spark .beat { opacity: 1 !important; scale: 1 !important; }
    .spark .dad { display: none !important; }
  }
"""
