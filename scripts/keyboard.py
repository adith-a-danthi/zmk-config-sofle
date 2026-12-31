#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["fonttools>=4.60"]
#
# [tool.ty.project-manager]
# script = "uv"
#
# [tool.ty.environment]
# root = ["."]
# ///
"""Draws the README header: a Sofle that types PHRASES using this keymap.

    git clone --branch v0.3.0 https://github.com/M165437/nice-view-gem path/to/nice-view-gem
    uv run scripts/keyboard.py Poppins-SemiBold.ttf Poppins-Medium.ttf path/to/nice-view-gem

Writes assets/keyboard-dark.svg and assets/keyboard-light.svg. Text is outlined
because GitHub serves SVGs as images, which cannot load web fonts.
"""

import random
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import NamedTuple, Protocol, cast

import nice_view_gem
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

PHRASES = ["Sofle keymap", "nice!nano & nice!view"]

THEMES = {
    "dark": {
        "text": "#f4f5f8",
        "case": "#1b1e25",
        "edge": "#323640",
        "cap": "#2e323c",
        "legend": "#b9bece",
        "mod": "#23262e",
        "screen": "#0a0b0e",
    },
    "light": {
        "text": "#23252a",
        "case": "#dfe2e9",
        "edge": "#c3c8d3",
        "cap": "#ffffff",
        "legend": "#4a4f5c",
        "mod": "#eef0f4",
        "screen": "#23252a",
    },
}
ACCENT = "#fd0037"
PIXEL = "#eceef3"
ON_ACCENT = "#ffffff"

# (mac layer, lower layer) legends, straight from config/sofle.keymap.
# None on the lower layer means &trans.
LEFT = [
    [("esc", None), ("1", "F1"), ("2", "F2"), ("3", "F3"), ("4", "F4"), ("5", "F5")],
    [("tab", "`"), ("Q", "1"), ("W", "2"), ("E", "3"), ("R", "4"), ("T", "5")],
    [("ctrl", None), ("A", "!"), ("S", "@"), ("D", "#"), ("F", "$"), ("G", "%")],
    [("shift", None), ("Z", "="), ("X", "-"), ("C", "+"), ("V", "{"), ("B", "}")],
]
RIGHT = [
    [
        ("6", "F6"),
        ("7", "F7"),
        ("8", "F8"),
        ("9", "F9"),
        ("0", "F10"),
        ("screenshot", "F11"),
    ],
    [("Y", "6"), ("U", "7"), ("I", "8"), ("O", "9"), ("P", "0"), ("bksp", "F12")],
    [("H", "^"), ("J", "&"), ("K", "*"), ("L", "("), (";", ")"), ("'", "|")],
    [("N", "["), ("M", "]"), (",", ";"), (".", ":"), ("/", "\\"), ("shift", None)],
]
LEFT_THUMB = ["caps", "alt", "gui", "lower", "space"]
RIGHT_THUMB = ["space", "raise", "enter", "alt", "gui"]
LAYER_NAMES = ["MAC", "LOWER"]  # display-name, as nice-view-gem shows it

WIDTH, HEIGHT = 880, 478
U = 52  # key pitch
STAGGER = [0.375, 0.375, 0.125, 0, 0.125, 0.25]  # pinky to inner column
HALF = 7.5 * U
TEXT_SIZE, TEXT_X, TEXT_Y = 60, 28, 72


type Span = tuple[float, float]


class Timeline(NamedTuple):
    """All times are in seconds."""

    presses: dict[str, list[Span]]
    glyphs: list[tuple[int, int, float, float]]  # phrase, index, typed, deleted
    caret: list[tuple[float, int, int]]  # time, phrase, characters before it
    lower: list[Span]  # while the lower layer is active
    total: float


class Glyph(Protocol):
    """The parts of a fontTools glyph used here, which it leaves untyped."""

    width: float

    def draw(self, pen: TransformPen) -> None: ...


class Head(Protocol):
    unitsPerEm: int


class Face:
    glyphs: Mapping[str, Glyph]
    cmap: dict[int, str]
    upm: int

    def __init__(self, path: str) -> None:
        font = TTFont(path)
        cmap = font.getBestCmap()
        if cmap is None:
            raise ValueError(f"no Unicode character map in {path}")
        self.cmap = cmap
        self.glyphs = cast("Mapping[str, Glyph]", font.getGlyphSet())
        self.upm = cast("Head", cast("object", font["head"])).unitsPerEm

    def advance(self, text: str, size: float) -> float:
        return sum(self.glyphs[self.cmap[ord(c)]].width for c in text) * size / self.upm

    def path(self, text: str, size: float, x: float, y: float) -> str:
        s = size / self.upm
        out: list[str] = []
        for c in text:
            glyph = self.glyphs[self.cmap[ord(c)]]
            pen = SVGPathPen(
                self.glyphs, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip(".")
            )
            glyph.draw(TransformPen(pen, (s, 0, 0, -s, x, y)))
            out.append(pen.getCommands())
            x += glyph.width * s
        return "".join(out)


def timeline() -> Timeline:
    """Simulate the typing."""
    rng = random.Random(7)
    left_hand = {k for row in LEFT for k, _ in row}
    on_lower = {
        low: k for row in LEFT + RIGHT for k, low in row if low and not low.isalnum()
    }
    presses: dict[str, list[Span]] = {}
    glyphs: list[tuple[int, int, float, float]] = []
    caret: list[tuple[float, int, int]] = [(0, 0, 0)]
    lower: list[Span] = []

    def press(key: str, a: float, b: float) -> None:
        presses.setdefault(key, []).append((a, b))

    def type_character(c: str, t: float) -> Span:
        """Returns when the character appears and when the next one can start."""
        if c in on_lower and c not in ";[]":
            t += 0.25
            press("L:lower", t, t + 0.95)
            lower.append((t + 0.05, t + 0.95))
            t += 0.5
            press(on_lower[c], t, t + 0.16)
            return t, t + 0.62

        key = "R:space" if c == " " else c.upper()
        if c.isupper():  # shift with the opposite hand
            side = "R" if key in left_hand else "L"
            press(f"{side}:shift", t, t + 0.3)
            t += 0.13
        press(key, t, t + 0.13)
        return t, t + rng.uniform(0.085, 0.15)

    t = 0.5
    for p, phrase in enumerate(PHRASES):
        born: list[float] = []
        for i, c in enumerate(phrase):
            typed, t = type_character(c, t)
            born.append(typed)
            caret.append((typed, p, i + 1))
        t += 2.6
        start = t
        for i in reversed(range(len(phrase))):
            glyphs.append((p, i, born[i], t))
            caret.append((t, p, i))
            t += 0.032
        press("bksp", start, t)
        t += 0.45
    return Timeline(presses, glyphs, caret, lower, t)


def percentage(total: float, time: float) -> str:
    return f"{time / total * 100:.2f}%"


def key_animations(
    presses: dict[str, list[Span]], total: float
) -> tuple[list[str], dict[str, str]]:
    css: list[str] = []
    names: dict[str, str] = {}
    for n, (ident, spans) in enumerate(presses.items()):
        spans = sorted(spans)
        merged = [spans[0]]
        for a, b in spans[1:]:
            # A repeat press must visibly lift, so trim the earlier one.
            if a < merged[-1][1] + 0.05:
                merged[-1] = (merged[-1][0], max(merged[-1][0] + 0.04, a - 0.05))
            merged.append((a, b))
        up = "transform:none;fill:var(--f);color:var(--l)"
        down = f"transform:translateY(3px);fill:{ACCENT};color:{ON_ACCENT}"
        frames = [f"0%,100%{{{up}}}"]
        for a, b in merged:
            frames += [
                f"{percentage(total, a - 0.025)}{{{up}}}",
                f"{percentage(total, a)},{percentage(total, b)}{{{down}}}",
                f"{percentage(total, b + 0.04)}{{{up}}}",
            ]
        names[ident] = f"k{n}"
        css.append(f"@keyframes k{n}{{{''.join(frames)}}}.k{n}{{animation-name:k{n}}}")
    return css, names


def key_art(
    ident: str,
    x: float,
    y: float,
    legend: str,
    c: Mapping[str, str],
    medium: Face,
    names: dict[str, str],
    low: str | None = None,
    *,
    h: float = 1,
    mod: bool = False,
    rot: float = 0,
) -> str:
    kw, kh = U - 6, h * U - 6
    cx, cy = x + kw / 2, y + kh / 2

    def label(text: str) -> str:
        if len(text) == 1:
            size = 17
        elif text[0] == "F":
            size = 13
        else:
            size = 11.5
        return medium.path(
            text, size, cx - medium.advance(text, size) / 2, cy + size * 0.34 - 1
        )

    art = f'<rect x="{x:g}" y="{y + 3:g}" width="{kw:g}" height="{kh:g}" rx="8" fill="{c["edge"]}"/>'
    cls = "k" + (" m" if mod else "") + (f" {names[ident]}" if ident in names else "")
    art += f'<g class="{cls}"><rect x="{x:g}" y="{y:g}" width="{kw:g}" height="{kh:g}" rx="8"/>'
    if low is None:
        art += f'<path fill="currentColor" d="{label(legend)}"/>'
    else:
        if legend == "screenshot":  # selection corners around a lens
            art += (
                f'<path class="l0" transform="translate({cx:g} {cy:g})" fill="none" '
                + 'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
                + 'stroke-linejoin="round" d="M-9-4.5V-6.5A2.5 2.5 0 0 1-6.5-9H-4.5'
                + "M4.5-9H6.5A2.5 2.5 0 0 1 9-6.5V-4.5M9 4.5V6.5A2.5 2.5 0 0 1 6.5 9H4.5"
                + 'M-4.5 9H-6.5A2.5 2.5 0 0 1-9 6.5V4.5M-3.5 0a3.5 3.5 0 1 0 7 0a3.5 3.5 0 1 0-7 0"/>'
            )
        else:
            art += f'<path class="l0" fill="currentColor" d="{label(legend)}"/>'
        art += f'<path class="l1" fill="currentColor" d="{label(low)}"/>'
    art += "</g>"
    return f'<g transform="rotate({rot} {cx:g} {cy:g})">{art}</g>' if rot else art


def place(x: float, side: str, w: float = U - 6) -> float:
    """Everything is laid out for the left hand; the right mirrors positions."""
    return HALF - x - w if side == "R" else x


def key_grid_art(
    side: str,
    c: Mapping[str, str],
    medium: Face,
    names: dict[str, str],
) -> list[str]:
    flip = side == "R"
    out: list[str] = []
    for r, row in enumerate(RIGHT if flip else LEFT):
        for i, (legend, low) in enumerate(row):
            col = 5 - i if flip else i
            ident = f"{side}:{legend}" if legend == "shift" else legend
            out.append(
                key_art(
                    ident,
                    place(col * U, side),
                    (r + STAGGER[col]) * U,
                    legend,
                    c,
                    medium,
                    names,
                    low,
                    mod=len(legend) != 1,
                )
            )
    return out


def thumb_art(
    side: str,
    c: Mapping[str, str],
    medium: Face,
    names: dict[str, str],
) -> list[str]:
    flip = side == "R"
    thumbs = RIGHT_THUMB[::-1] if flip else LEFT_THUMB
    # x, y, height, tilt; the two inner keys fan out as in ZMK's Sofle layout.
    spots = [
        (1.68, 4.32, 1, 0),
        (2.68, 4.2, 1, 0),
        (3.68, 4.2, 1, 0),
        (4.785, 4.333, 1, 12),
        (5.855, 4.132, 1.5, 24),
    ]
    out: list[str] = []
    for legend, (x, y, h, tilt) in zip(thumbs, spots, strict=True):
        out.append(
            key_art(
                f"{side}:{legend}",
                place(x * U, side),
                y * U,
                legend,
                c,
                medium,
                names,
                h=h,
                mod=True,
                rot=-tilt if flip else tilt,
            )
        )
    return out


def keyboard_half(
    side: str,
    c: Mapping[str, str],
    medium: Face,
    names: dict[str, str],
    screens: dict[str, str],
) -> str:
    flip = side == "R"

    pts = [
        (-4, 0.33 * U),
        (1.95 * U, 0.33 * U),
        (2.05 * U, 0.08 * U),
        (2.95 * U, 0.08 * U),
        (3.05 * U, -0.04 * U),
        (3.9 * U, -0.04 * U),
        (4.05 * U, 0.08 * U),
        (6.95 * U, 0.2 * U),
        (6.95 * U, 3.6 * U),
        (7.2 * U, 4.4 * U),
        (6.5 * U, 5.84 * U),
        (4.7 * U, 5.3 * U),
        (1.5 * U, 5.3 * U),
        (1.4 * U, 4.45 * U),
        (-4, 4.35 * U),
    ]
    d = "M" + "L".join(f"{HALF - x if flip else x:g} {y:g}" for x, y in pts) + "Z"
    out = [
        f'<path d="{d}" fill="{c["case"]}" stroke="{c["edge"]}" stroke-width="20" stroke-linejoin="round"/>',
        f'<path d="{d}" fill="{c["case"]}" stroke="{c["case"]}" stroke-width="17" stroke-linejoin="round"/>',
    ]
    out.extend(key_grid_art(side, c, medium, names))
    out.extend(thumb_art(side, c, medium, names))

    # nice!view running nice-view-gem, and the rotary encoder.
    ox, ow = place(5.98 * U, side, 50), 50
    out.append(
        f'<rect x="{ox:g}" y="{0.27 * U:g}" width="{ow}" height="110" rx="5" fill="{c["screen"]}"/>'
        + f'<g transform="translate({ox + 2.9:g} {0.27 * U + 3:g}) scale(.65)" fill="{PIXEL}">'
        + f"{screens[side]}</g>"
    )
    ex, ey = ox + ow / 2, 3.18 * U
    out.append(
        f'<circle cx="{ex:g}" cy="{ey + 3:g}" r="19" fill="{c["edge"]}"/>'
        + f'<circle cx="{ex:g}" cy="{ey:g}" r="19" fill="{c["cap"]}"/>'
        + f'<path d="M{ex:g} {ey - 14:g}v7" stroke="{c["legend"]}" stroke-width="2.5" stroke-linecap="round"/>'
    )
    return "".join(out)


def windows(
    name: str, spans: list[Span], inside: int, outside: int, total: float
) -> str:
    frames = [f"0%{{opacity:{outside}}}"]
    for a, b in spans:
        frames += [
            f"{percentage(total, a)}{{opacity:{inside}}}",
            f"{percentage(total, b)}{{opacity:{outside}}}",
        ]
    return f"@keyframes {name}{{{''.join(frames)}}}"


def visible(name: str, start: float, end: float, total: float) -> str:
    """Shows class `name` only from start to end."""
    keyframes = windows(name, [(start, end)], 1, 0, total)
    return f"{keyframes}.{name}{{animation-name:{name}}}"


def pixels(lit: nice_view_gem.Pixels, attrs: str = "") -> str:
    return f'<path{attrs} d="{nice_view_gem.path(lit)}"/>'


def build(theme: str, bold: Face, medium: Face, gem: nice_view_gem.Gem) -> str:
    c = THEMES[theme]
    presses, glyphs, caret, lower, total = timeline()
    css, names = key_animations(presses, total)

    css += [windows("l0", lower, 0, 1, total), windows("l1", lower, 1, 0, total)]

    left = pixels(gem.status(95) | gem.wpm_frame() | gem.profiles())
    for n, name in enumerate(LAYER_NAMES):
        left += pixels(gem.layer(name), f' class="l{n}"')
    releases = [b for k, v in presses.items() if k != "L:lower" for _, b in v]
    typed = max(b for p, _, b, _ in glyphs if p == 0) + 1  # still frame
    for n, (a, b, history) in enumerate(nice_view_gem.wpm_history(releases, total)):
        css.append(visible(f"w{n}", a, b, total))
        rest = "" if a <= typed < b else ' opacity="0"'
        left += pixels(gem.wpm(history), f' class="t w{n}"{rest}')
    # The right half only shows its own status and, with the animation turned
    # off in sofle.conf, one frame of the crystal.
    screens = {"L": left, "R": pixels(gem.status(100) | gem.crystal(1))}

    offsets = [
        [bold.advance(p[:i], TEXT_SIZE) for i in range(len(p) + 1)] for p in PHRASES
    ]
    text: list[str] = []
    for p, i, a, b in glyphs:
        ch = PHRASES[p][i]
        if ch == " ":
            continue
        css.append(visible(f"t{p}_{i}", a, b, total))
        # Phrase 0 is the resting state when animation is off.
        rest = "" if p == 0 else ' opacity="0"'
        text.append(
            f'<path class="t t{p}_{i}"{rest} d="{bold.path(ch, TEXT_SIZE, TEXT_X + offsets[p][i], TEXT_Y)}"/>'
        )
    css.append(
        "@keyframes caret{"
        + "".join(
            f"{percentage(total, t)}{{transform:translateX({offsets[p][i]:.1f}px)}}"
            for t, p, i in caret
        )
        + "}"
    )

    style = (
        f".k{{--f:{c['cap']};--l:{c['legend']};fill:var(--f);color:var(--l)}}"
        + f".m{{--f:{c['mod']}}}.l1{{opacity:0}}"
        + f".caret{{transform:translateX({offsets[0][-1]:.1f}px)}}"
        + "@media (prefers-reduced-motion:no-preference){"
        + f".k,.t,.l0,.l1,.caret{{animation-duration:{total:.2f}s;animation-iteration-count:infinite}}"
        + ".k{animation-timing-function:linear}.t,.l0,.l1,.caret{animation-timing-function:step-end}"
        + ".l0{animation-name:l0}.l1{animation-name:l1}.caret{animation-name:caret}"
        + ".blink{animation:blink 1.1s step-end infinite}@keyframes blink{55%{opacity:0}}"
        + "".join(css)
        + "}"
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-labelledby="t">'
        + f'<title id="t">A Sofle split keyboard typing: {". ".join(PHRASES).replace("&", "&amp;")}.</title>'
        + f"<style>{style}</style>"
        + f'<g fill="{c["text"]}">{"".join(text)}</g>'
        + f'<g class="caret"><rect class="blink" x="{TEXT_X + 5}" y="{TEXT_Y - 48}" width="5" height="58" rx="1" fill="{ACCENT}"/></g>'
        + f'<g transform="translate(46 122) rotate(4)">{keyboard_half("L", c, medium, names, screens)}</g>'
        + f'<g transform="translate({WIDTH - 46} 122) rotate(-4) translate({-HALF:g} 0)">{keyboard_half("R", c, medium, names, screens)}</g>'
        + "</svg>\n"
    )


def main() -> None:
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    bold, medium = Face(sys.argv[1]), Face(sys.argv[2])
    gem = nice_view_gem.Gem(sys.argv[3])
    assets = Path(__file__).resolve().parent.parent / "assets"
    assets.mkdir(exist_ok=True)
    for theme in THEMES:
        _ = (assets / f"keyboard-{theme}.svg").write_text(
            build(theme, bold, medium, gem)
        )


if __name__ == "__main__":
    main()
