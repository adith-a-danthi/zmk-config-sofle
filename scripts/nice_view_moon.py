# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Draws the nice_view_moon status screens as SVG paths.

Compiles the shield's own drawing code with the system's C compiler, so the picture
always matches the firmware. Coordinates are portrait, 68x160, as you look at the display.
"""

import subprocess
import tempfile
from itertools import pairwise
from pathlib import Path

type Point = tuple[int, int]
type Pixels = set[Point]

SHIELD = Path(__file__).resolve().parent.parent / "boards/shields/nice_view_moon"
PANEL_WIDTH, PANEL_HEIGHT = 160, 68  # landscape, as the panel is wired

PROGRAM = """
#include <stdio.h>
#include "moon.h"

int main(void) {
    uint8_t buffer[MOON_BUFFER_SIZE];
    struct moon_state state = {%s};
    moon_draw(buffer, &state);
    return fwrite(buffer, 1, sizeof(buffer), stdout) != sizeof(buffer);
}
"""


def draw(state: str, *, central: bool) -> Pixels:
    with tempfile.TemporaryDirectory() as directory:
        source, program = Path(directory) / "main.c", Path(directory) / "moon"
        _ = source.write_text(PROGRAM % state)
        flags = ["-DCONFIG_ZMK_SPLIT", "-DCONFIG_NICE_VIEW_MOON_LOW_BATTERY=20"]
        if central:
            flags.append("-DCONFIG_ZMK_SPLIT_ROLE_CENTRAL")
        sources = [source, SHIELD / "moon.c", SHIELD / "art.c"]
        _ = subprocess.run(
            ["cc", *flags, f"-I{SHIELD}", *sources, "-o", program], check=True
        )
        data = subprocess.run([program], check=True, capture_output=True).stdout
    return {
        (x, PANEL_WIDTH - 1 - column)
        for x in range(PANEL_HEIGHT)
        for column in range(PANEL_WIDTH)
        if data[x * (PANEL_WIDTH // 8) + column // 8] >> (7 - column % 8) & 1
    }


def left(layer: str, battery: int) -> Pixels:
    """Mac mode on battery, connected over Bluetooth with the first profile."""
    state = f'.battery = {battery}, .layer_name = "{layer}"'
    return draw(f"{state}, .output = MOON_OUTPUT_BLUETOOTH", central=True)


def right(battery: int) -> Pixels:
    """On battery and linked to the left half."""
    return draw(f".battery = {battery}, .connected = true", central=False)


def path(pixels: Pixels) -> str:
    """Traces the outlines, as separate rectangles would show faint seams."""
    edges: dict[Point, list[Point]] = {}
    for x, y in sorted(pixels, key=lambda p: (p[1], p[0])):
        # Clockwise, leaving out the sides shared with another pixel.
        for neighbor, start, end in (
            ((x, y - 1), (x, y), (x + 1, y)),
            ((x + 1, y), (x + 1, y), (x + 1, y + 1)),
            ((x, y + 1), (x + 1, y + 1), (x, y + 1)),
            ((x - 1, y), (x, y + 1), (x, y)),
        ):
            if neighbor not in pixels:
                edges.setdefault(start, []).append(end)

    out: list[str] = []
    while edges:
        start = next(iter(edges))
        points = [start]
        while points[-1] in edges:
            ends = edges[points[-1]]
            point = ends.pop()
            if not ends:
                del edges[points[-1]]
            if len(points) > 1 and (
                points[-2][0] == points[-1][0] == point[0]
                or points[-2][1] == points[-1][1] == point[1]
            ):
                points[-1] = point
            else:
                points.append(point)
            if point == start:
                break
        out.append(f"M{start[0]} {start[1]}")
        for (x0, y0), (x1, y1) in pairwise(points[:-1]):
            out.append(f"h{x1 - x0}" if y0 == y1 else f"v{y1 - y0}")
        out.append("z")
    return "".join(out)
