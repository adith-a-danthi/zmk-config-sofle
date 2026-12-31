# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Redraws the nice-view-gem v0.3.0 status screens as SVG paths.

Follows boards/shields/nice_view_gem/widgets in https://github.com/M165437/nice-view-gem
(MIT, Michael Schmidt-Voigt; crystal by Trixelized, Pixel Operator font by Jayvee
Enaguas) and reads the bitmaps and font from a checkout of it. Coordinates are
portrait, 68x160, as you look at the display.
"""

import math
import re
from collections.abc import Iterable
from itertools import pairwise
from pathlib import Path
from typing import Literal

type Point = tuple[int, int]
type Pixels = set[Point]

MIDDLE, BOTTOM = 44, 129  # y of the canvases below the top one


class Gem:
    images: dict[str, tuple[list[int], int, int]]
    bitmap: list[int]
    glyphs: list[tuple[int, int, int, int, int]]

    def __init__(self, checkout: str | Path) -> None:
        assets = Path(checkout) / "boards/shields/nice_view_gem/assets"
        self.images = {}
        for name in ("images.c", "crystal.c"):
            for m in re.finditer(
                r"(\w+)_map\[\] = \{.*?#endif(.*?)\};.*?\.w = (\d+).*?\.h = (\d+)",
                (assets / name).read_text(),
                re.DOTALL,
            ):
                self.images[m[1]] = (self._bytes(m[2]), int(m[3]), int(m[4]))
        font = (assets / "pixel_operator_mono.c").read_text()
        bitmap = re.search(r"glyph_bitmap\[\] = \{(.*?)\};", font, re.DOTALL)
        if bitmap is None:
            raise ValueError("no glyph bitmap in pixel_operator_mono.c")
        self.bitmap = self._bytes(bitmap[1])
        self.glyphs = [
            (int(g[1]), int(g[2]), int(g[3]), int(g[4]), int(g[5]))
            for g in re.finditer(
                r"bitmap_index = (\d+),\s*\.adv_w = \d+,\s*\.box_w = (\d+),"
                + r"\s*\.box_h = (\d+),\s*\.ofs_x = (-?\d+),\s*\.ofs_y = (-?\d+)",
                font,
            )
        ]

    @staticmethod
    def _bytes(source: str) -> list[int]:
        return [int(b[1], 16) for b in re.finditer(r"0x([0-9a-fA-F]{1,2})\b", source)]

    def image(self, name: str, x: int, y: int) -> Pixels:
        data, w, h = self.images[name]
        stride = (w + 7) // 8
        return {
            (x + i, y + j)
            for j in range(h)
            for i in range(w)
            if data[j * stride + i // 8] >> (7 - i % 8) & 1
        }

    def text(
        self,
        text: str,
        x: int,
        y: int,
        width: int,
        align: Literal["left", "center", "right"] = "left",
    ) -> Pixels:
        spare = width - 8 * len(text)
        x += {"left": 0, "center": spare // 2, "right": spare}[align]
        out: Pixels = set()
        for n, c in enumerate(text):
            index, w, h, dx, dy = self.glyphs[ord(c) - 31]
            for bit in range(w * h):
                if self.bitmap[index + bit // 8] >> (7 - bit % 8) & 1:
                    out.add((x + 8 * n + dx + bit % w, y + 11 - h - dy + bit // w))
        return out

    def status(self, battery: int) -> Pixels:
        """Top canvas of both halves: Bluetooth connected, on battery."""
        badge = {(x, y) for x in range(43, 67) for y in range(15)}
        area = {(x, y) for x in range(49, 61) for y in range(15)}
        return (
            self.text("SIG", 0, 1, 25)
            | (badge - area)
            | self.image("bt", 49, 0)
            | self.text("BAT", 0, 19, 25)
            | self.text(f"{battery}%", 26, 19, 42, "right")
        )

    def wpm_frame(self) -> Pixels:
        """The parts of the middle canvas that never change."""
        return (
            self.image("gauge", 16, MIDDLE)
            | self.image("grid", 0, MIDDLE + 21)
            | self.text("WPM", 0, MIDDLE + 57, 25)
        )

    def wpm(self, history: list[int]) -> Pixels:
        """Needle, graph and number, with CONFIG_NICE_VIEW_GEM_WPM_FIXED_RANGE=n."""
        angle = math.radians(225 + history[-1] / (max(history) or 100) * 90)
        start, end = (
            (33 + int(r * math.cos(angle)), MIDDLE + 23 + int(r * math.sin(angle)))
            for r in (13, 25.45585)
        )
        low, span = min(history), (max(history) - min(history)) or 1
        graph = [
            (int(i * 7.4), MIDDLE + 53 - (v - low) * 32 // span)
            for i, v in enumerate(history)
        ]
        out = line(start, end)
        for a, b in pairwise(graph):
            out |= line(a, b, thick=True)
        return out | self.text(str(history[-1]), 26, MIDDLE + 57, 42, "right")

    def profiles(self) -> Pixels:
        """Five profile dots with the first one active."""
        square = {(18 + x, BOTTOM + y) for x in range(3) for y in range(3)}
        return self.image("profiles", 18, BOTTOM) | square

    def layer(self, name: str) -> Pixels:
        return self.text(name[:9].upper(), 0, BOTTOM + 17, 68, "center")

    def crystal(self, frame: int) -> Pixels:
        """Peripheral art. Stored for the display's native landscape orientation."""
        return {(y, 159 - x) for x, y in self.image(f"crystal_{frame:02}", 36, 0)}


def line(a: Point, b: Point, *, thick: bool = False) -> Pixels:
    (x0, y0), (x1, y1) = a, b
    steps = max(abs(x1 - x0), abs(y1 - y0)) or 1
    out: Pixels = set()
    for i in range(steps + 1):
        x = round(x0 + (x1 - x0) * i / steps)
        y = round(y0 + (y1 - y0) * i / steps)
        out.add((x, y))
        if thick:
            out.add((x, y - 1) if abs(x1 - x0) >= abs(y1 - y0) else (x + 1, y))
    return out


def path(pixels: Pixels) -> str:
    """One rectangle per horizontal run of lit pixels."""
    out: list[list[int]] = []
    for x, y in sorted(pixels, key=lambda p: (p[1], p[0])):
        if out and out[-1][1] == y and out[-1][0] + out[-1][2] == x:
            out[-1][2] += 1
        else:
            out.append([x, y, 1])
    return "".join(f"M{x} {y}h{n}v1h-{n}z" for x, y, n in out)


def wpm_history(
    releases: Iterable[float], total: float
) -> list[tuple[float, float, list[int]]]:
    """Run ZMK's WPM counter over the looping key presses until it settles.

    Returns (start, end, last ten values) spans for one loop. Like ZMK, every
    key release counts, modifiers included.
    """
    history, counter, count = [0] * 10, 0, 0
    spans: list[tuple[float, float, list[int]]] = []
    loops = 6
    pending = sorted(t + n * total for t in releases for n in range(loops))
    begin = (loops - 1) * total
    shown = 0.0
    for tick in range(1, math.ceil(loops * total)):
        while pending and pending[0] <= tick:
            del pending[0]
            count += 1
        counter += 1
        value = int((count / 5) / (counter / 60)) & 0xFF
        if value != history[-1]:
            if tick > begin:
                spans.append((shown, tick - begin, history))
                shown = tick - begin
            history = [*history[1:], value]
        if counter == 5:
            counter = count = 0
    return [*spans, (shown, total, history)]
