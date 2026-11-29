"""Serve Meters fridge magnet styled after a square multifunction panel power meter.

Square body with rounded corners, a brand strip with the Serve Meters logo, a large LCD
with a load bar and three rows of seven-segment readings (U, I, P), and four buttons along
the bottom (H, P, E, V/A).

Layers and parts are the same as the dial magnet: a blue body, white inlays flush with it
(brand strip, LCD, buttons), and blue and green details standing proud of the white.
The artwork is drawn on a 200 x 200 unit canvas (y down) and scaled to the chosen size.
"""

from __future__ import annotations

import math

import numpy as np
from manifold3d import CrossSection, JoinType, Manifold

from .base import BuildResult, Param, Part, Template, pack_on_plate
from .dial_magnet import BLUE, GREEN, WHITE, _cs, _logo_shapes, _text

SEGMENTS = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd",
            "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg"}


def _rrect(x, y, w, h, r) -> CrossSection:
    r = min(r, w / 2 - 0.01, h / 2 - 0.01)
    return CrossSection.square([w - 2 * r, h - 2 * r]).translate([x + r, y + r]).offset(r, JoinType.Round, 2.0, 24)


def _digit(x, y, w, h, t, ch, skew=0.1) -> CrossSection:
    """One seven-segment digit, top-left at (x, y), in canvas units (y down)."""
    hh = h / 2

    def hseg(cx, cy):
        return [(cx - w/2 + t/2, cy), (cx - w/2 + t, cy - t/2), (cx + w/2 - t, cy - t/2),
                (cx + w/2 - t/2, cy), (cx + w/2 - t, cy + t/2), (cx - w/2 + t, cy + t/2)]

    def vseg(cx, cy, length):
        return [(cx, cy - length/2 + t/2), (cx + t/2, cy - length/2 + t), (cx + t/2, cy + length/2 - t),
                (cx, cy + length/2 - t/2), (cx - t/2, cy + length/2 - t), (cx - t/2, cy - length/2 + t)]

    cx = x + w / 2
    segs = {"a": hseg(cx, y + t/2), "g": hseg(cx, y + hh), "d": hseg(cx, y + h - t/2),
            "f": vseg(x + t/2, y + hh/2 + t/4, hh), "b": vseg(x + w - t/2, y + hh/2 + t/4, hh),
            "e": vseg(x + t/2, y + hh + hh/2 - t/4, hh), "c": vseg(x + w - t/2, y + hh + hh/2 - t/4, hh)}
    out = CrossSection()
    for s in SEGMENTS[ch]:
        # shrink each segment a touch so neighbours stay separate, like a real LCD
        ring = [(px + skew * (y + h - py), py) for px, py in segs[s]]
        out = out + _cs([ring]).offset(-0.25, JoinType.Miter)
    return out


def _reading(value: float) -> str:
    """Format a reading to 4 digits with a decimal point, like a panel meter."""
    value = abs(value)
    if value < 10:
        return f"{value:.3f}"
    if value < 100:
        return f"{value:.2f}"
    if value < 1000:
        return f"{value:.1f}"
    return f"{min(value, 9999):.0f}"


class PanelMagnetTemplate(Template):
    name = "Serve Meters panel meter magnet"
    single_object = True
    description = (
        "Square fridge magnet styled after a multifunction panel power meter: Serve Meters logo "
        "strip, an LCD with a load bar and three rows of readings, and four buttons."
    )
    params = [
        Param("size", "Magnet size (square)", 80, 60, 150,
              help="Width and height. 80 mm keeps every stroke at least 0.6 mm wide."),
        Param("volts", "Reading: voltage", 480.0, 0, 9999, unit="V"),
        Param("amps", "Reading: current", 120.5, 0, 9999, unit="A"),
        Param("kilowatts", "Reading: power", 100.0, 0, 9999, unit="kW"),
        Param("load", "Load bar segments lit", 8, 0, 10, unit="",
              help="How many of the 10 load-bar segments are filled."),
        Param("magnet_d", "Magnet diameter (disc)", 12, 3, 40),
        Param("magnet_t", "Magnet thickness", 3, 1, 10),
        Param("magnet_count", "Number of magnets", 1, 1, 4, unit="",
              help="1 in the middle, or up to 4 spread toward the corners."),
        Param("magnet_fit", "Magnet pocket clearance", 0.2, 0, 1),
        Param("face_layer", "Face layer thickness", 0.8, 0.4, 2),
        Param("raised", "Detail height above face", 0.4, 0, 1.6),
    ]

    def artwork(self, v):
        """Returns (outline, white, blue, green) in canvas units, y down."""
        outline = _rrect(4, 4, 192, 192, 18)
        strip = _rrect(20, 14, 160, 40, 6)
        lcd = _rrect(20, 60, 160, 92, 6)
        buttons = CrossSection()
        blue = CrossSection()
        for i, label in enumerate(("H", "P", "E", "V/A")):
            x = 20 + i * 41.33
            buttons = buttons + _rrect(x, 160, 36, 24, 6)
            blue = blue + _text(label, x + 18, 176.5, 9, max_width=28)
        white = strip + lcd + buttons

        logo = _logo_shapes(57, 16.2, 86)  # as large as the strip allows: keeps METERS printable
        blue = blue + logo["blue"]
        green = logo["green"]

        # Load bar across the top of the LCD: lit segments green, the rest as blue outlines.
        for i in range(10):
            seg = _rrect(48 + i * 11.6, 66, 8.6, 6, 1)
            if i < int(v["load"]):
                green = green + seg
            else:
                blue = blue + (seg - seg.offset(-1.6, JoinType.Miter))
        # Three rows: label, 4 digits with a decimal point, unit.
        rows = (("U", _reading(v["volts"]), "V"), ("I", _reading(v["amps"]), "A"), ("P", _reading(v["kilowatts"]), "kW"))
        w, h, t, gap = 15.0, 20.0, 3.4, 5.0
        for r, (label, digits, unit) in enumerate(rows):
            y = 78 + r * 24
            green = green + _text(label, 34, y + 16, 10)
            x = 52.0
            for ch in digits:
                if ch == ".":
                    blue = blue + CrossSection.square([3.4, 3.4]).translate([x - gap + 1.6, y + h - 3.4])
                    x += 2.6  # room so the point stands clear of the digits either side
                    continue
                blue = blue + _digit(x, y, w, h, t, ch)
                x += w + gap
            green = green + _text(unit, 160, y + 16, 10, max_width=30)
        return outline, white, blue - green, green

    def build(self, v: dict[str, float]) -> BuildResult:
        size = v["size"]
        k = size / 200.0

        def to_mm(cs: CrossSection) -> CrossSection:
            return cs.translate([-100, -100]).scale([k, -k])

        outline, white, blue2d, green2d = (to_mm(c) for c in self.artwork(v))
        blue2d, green2d = blue2d ^ white, green2d ^ white
        pocket_d = v["magnet_d"] + 2 * v["magnet_fit"]
        pocket_h = v["magnet_t"] + 0.2
        base_t = max(2.0, pocket_h + 0.8)
        face_t, raised = v["face_layer"], v["raised"]
        top = base_t + face_t

        body = Manifold.extrude(outline, top) - Manifold.extrude(white, face_t + 1).translate([0, 0, base_t])
        n = int(v["magnet_count"])
        d = size * 0.28
        spots = {1: [(0, 0)], 2: [(-d, 0), (d, 0)], 3: [(-d, -d), (d, -d), (0, d)],
                 4: [(-d, -d), (d, -d), (-d, d), (d, d)]}[n]
        for x, y in spots:
            body = body - Manifold.cylinder(pocket_h + 0.01, pocket_d / 2, circular_segments=64).translate(
                [x, y, -0.01])
        face = Manifold.extrude(white - blue2d - green2d, face_t).translate([0, 0, base_t])
        blue_detail = Manifold.extrude(blue2d, face_t + raised).translate([0, 0, base_t])
        green_detail = Manifold.extrude(green2d, face_t + raised).translate([0, 0, base_t])

        parts = [
            Part("Blue - body", body, BLUE),
            Part("White - logo strip, display and buttons", face, WHITE),
            Part("Blue - logo, digits and button letters", blue_detail, BLUE),
            Part("Green - logo arrow, load bar and labels", green_detail, GREEN),
        ]
        placed, _ = pack_on_plate([Part("Magnet", body, BLUE)], 256)
        b, o = placed[0].solid.bounding_box(), body.bounding_box()
        shift = [b[0] - o[0], b[1] - o[1], 0]
        print_parts = [Part(p.name, p.solid.translate(shift), p.color) for p in parts]
        notes = [
            f"{size:.0f} mm square, {top + raised:.1f} mm thick. The details stand {raised:.1f} mm proud.",
            "Bambu Studio: one object with 4 parts. Set the parts named Blue to blue, White to "
            "white, and Green to green. Print face up, with supports off.",
            f"Magnet: {n} x {v['magnet_d']:g} x {v['magnet_t']:g} mm disc{'s' if n > 1 else ''}. "
            f"Each pocket is {pocket_d:.1f} mm wide and {pocket_h:.1f} mm deep. Press in and add a drop of CA glue.",
        ]
        return BuildResult(parts, print_parts, notes)
