#!/usr/bin/env python3
"""FIRST NOTE: Badge Presentation Sprint (round 2) -- STAMP CLOSE-UP.

Draws a 1024x1024 PNG presentation of the FIRST NOTE stamp from the
Detail Passport: a large gold seal as the unmistakable subject, with the
name, Prelude Pass number and 8-note melody in large type below it.

Python standard library only. Own PNG encoder (zlib) and own 5x7 bitmap
font. Deterministic: two runs produce byte-identical output.

Usage: python3 main.py [output_path]   (default /output/entry.png)
"""

import math
import os
import struct
import sys
import zlib

W = 1024
H = 1024

# Palette
NAVY = (10, 27, 51)        # #0A1B33 background
NAVY_DEEP = (6, 18, 36)    # deeper navy for the ribbon band
GOLD = (201, 162, 39)      # #C9A227
GOLD_BRIGHT = (232, 199, 102)  # #E8C766
GOLD_DARK = (138, 109, 27)     # dark gold ring
GOLD_DISC = (154, 123, 36)     # darker gold inner disc
CREAM = (245, 239, 224)    # #F5EFE0

# ---------------------------------------------------------------- pixel buffer
buf = bytearray(W * H * 3)


def fill_bg(color):
    r, g, b = color
    for i in range(0, len(buf), 3):
        buf[i] = r
        buf[i + 1] = g
        buf[i + 2] = b


def set_px(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i] = color[0]
        buf[i + 1] = color[1]
        buf[i + 2] = color[2]


def fill_rect(x0, y0, x1, y1, color):
    x0 = max(0, int(x0))
    y0 = max(0, int(y0))
    x1 = min(W - 1, int(x1))
    y1 = min(H - 1, int(y1))
    for y in range(y0, y1 + 1):
        base = (y * W + x0) * 3
        for x in range(x0, x1 + 1):
            buf[base] = color[0]
            buf[base + 1] = color[1]
            buf[base + 2] = color[2]
            base += 3


def draw_line(x0, y0, x1, y1, color, thick=1):
    """Bresenham line with square-ish thickness."""
    x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    half = thick // 2
    while True:
        fill_rect(x0 - half, y0 - half, x0 + half, y0 + half, color)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def draw_disc(cx, cy, r, color):
    """Filled circle."""
    cx, cy, r = int(round(cx)), int(round(cy)), int(round(r))
    for y in range(cy - r, cy + r + 1):
        dy = y - cy
        span = int(math.sqrt(max(0, r * r - dy * dy)))
        fill_rect(cx - span, y, cx + span, y, color)


def draw_ring(cx, cy, r, color, thick=3):
    """Circle outline of given thickness."""
    for k in range(thick):
        rr = r - thick // 2 + k
        _circle_outline(cx, cy, rr, color)


def _circle_outline(cx, cy, r, color):
    x = 0
    y = r
    d = 3 - 2 * r
    while x <= y:
        for px, py in ((cx + x, cy + y), (cx - x, cy + y), (cx + x, cy - y),
                       (cx - x, cy - y), (cx + y, cy + x), (cx - y, cy + x),
                       (cx + y, cy - x), (cx - y, cy - x)):
            set_px(px, py, color)
        if d < 0:
            d += 4 * x + 6
        else:
            d += 4 * (x - y) + 10
            y -= 1
        x += 1


def draw_ellipse_filled(cx, cy, rx, ry, tilt_deg, color, outline=False):
    """Filled (or outline-only) ellipse, rotated by tilt_deg clockwise."""
    tilt = math.radians(tilt_deg)
    ct, st = math.cos(tilt), math.sin(tilt)
    for y in range(int(cy - ry - rx), int(cy + ry + rx) + 1):
        for x in range(int(cx - rx - ry), int(cx + rx + ry) + 1):
            dx, dy = x - cx, y - cy
            # rotate point back by -tilt into ellipse frame
            ex = dx * ct + dy * st
            ey = -dx * st + dy * ct
            v = (ex / rx) ** 2 + (ey / ry) ** 2
            if outline:
                if 0.72 <= v <= 1.0:
                    set_px(x, y, color)
            else:
                if v <= 1.0:
                    set_px(x, y, color)


def draw_bezier_thick(p0, p1, p2, color, radius):
    """Quadratic bezier sampled with filled discs (for the note flag)."""
    steps = 60
    for i in range(steps + 1):
        t = i / steps
        mt = 1 - t
        x = mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0]
        y = mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]
        draw_disc(x, y, radius, color)

# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 bits, '1' = ink.
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    '#': ("01010", "01010", "11111", "01010", "01010", "11111", "01010"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    '\u2014': ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    '\u00b7': ("00000", "00000", "01100", "01100", "00000", "00000", "00000"),
    'a': ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    'i': ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    'm': ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    'z': ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def draw_glyph(x, y, ch, scale, color):
    glyph = FONT.get(ch)
    if glyph is None:
        return
    for row in range(7):
        bits = glyph[row]
        for col in range(5):
            if bits[col] == '1':
                fill_rect(x + col * scale, y + row * scale,
                          x + col * scale + scale - 1,
                          y + row * scale + scale - 1, color)


def draw_text(x, y, s, scale, color):
    for ch in s:
        draw_glyph(x, y, ch, scale, color)
        x += 6 * scale
    return x


def draw_text_centered(cx, y, s, scale, color):
    draw_text(cx - text_width(s, scale) // 2, y, s, scale, color)


def draw_glyph_rotated(cx, cy, ch, scale, color, theta):
    """Draw one glyph centred at (cx, cy), rotated clockwise by theta radians."""
    glyph = FONT.get(ch)
    if glyph is None:
        return
    ct, st = math.cos(theta), math.sin(theta)
    for row in range(7):
        bits = glyph[row]
        for col in range(5):
            if bits[col] == '1':
                lx = (col - 2) * scale
                ly = (row - 3) * scale
                rx = lx * ct - ly * st
                ry = lx * st + ly * ct
                fill_rect(int(round(cx + rx - scale / 2)),
                          int(round(cy + ry - scale / 2)),
                          int(round(cx + rx + scale / 2)),
                          int(round(cy + ry + scale / 2)), color)


def draw_arc_text(cx, cy, r, s, scale, color, a0_deg, a1_deg, inward=False):
    """Text along a circular arc. Angles in degrees, 0 = east, clockwise
    (image y grows downward). inward=True: glyphs face the centre (for the
    bottom arc, reading left to right)."""
    n = len(s)
    for i, ch in enumerate(s):
        t = i / (n - 1) if n > 1 else 0.5
        a = a0_deg + (a1_deg - a0_deg) * t
        rad = math.radians(a)
        px = cx + r * math.cos(rad)
        py = cy + r * math.sin(rad)
        theta = math.radians(a - 90) if inward else math.radians(a + 90)
        draw_glyph_rotated(px, py, ch, scale, color, theta)

# ---------------------------------------------------------------- PNG encoder
def png_chunk(ctype, data):
    chunk = ctype + data
    return struct.pack(">I", len(data)) + chunk + struct.pack(
        ">I", zlib.crc32(chunk) & 0xFFFFFFFF)


def encode_png():
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw += buf[y * W * 3:(y + 1) * W * 3]
    comp = zlib.compress(bytes(raw), 9)
    return (b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", ihdr)
            + png_chunk(b"IDAT", comp) + png_chunk(b"IEND", b""))

# ---------------------------------------------------------------- drawing
def draw():
    fill_bg(NAVY)

    # Double gold frame: outer 10 px from edge, inner 24 px, 3 px thick.
    for off in (10, 24):
        for t in range(3):
            o = off + t
            draw_line(o, o, W - 1 - o, o, GOLD)
            draw_line(o, H - 1 - o, W - 1 - o, H - 1 - o, GOLD)
            draw_line(o, o, o, H - 1 - o, GOLD)
            draw_line(W - 1 - o, o, W - 1 - o, H - 1 - o, GOLD)

    # ---- top ribbon (small, must not compete with the seal)
    draw_text_centered(W // 2, 48, "SYMPHONY \u00b7 DETAIL PASSPORT", 3, GOLD_BRIGHT)
    draw_text_centered(W // 2, 82, "FIRST NOTE STAMP \u2014 FIRST CHECK-IN", 2, GOLD)

    # ---- the FIRST NOTE seal: centre (512, 430), ~620 px across
    cx, cy = 512, 430
    # scalloped / notched stamp edge: ring of small gold bumps
    for k in range(60):
        a = 2 * math.pi * k / 60
        draw_disc(cx + 300 * math.cos(a), cy + 300 * math.sin(a), 14, GOLD)
    # main disc
    draw_disc(cx, cy, 302, GOLD)
    # outer ring (dark gold) and darker inner disc
    draw_ring(cx, cy, 288, GOLD_DARK, 4)
    draw_disc(cx, cy, 280, GOLD_DISC)
    draw_ring(cx, cy, 280, GOLD_DARK, 3)
    # thin bright ring just inside the disc edge
    draw_ring(cx, cy, 262, GOLD_BRIGHT, 2)

    # curved text on the ring: FIRST NOTE (top), DAY 1 (bottom)
    draw_arc_text(cx, cy, 238, "FIRST NOTE", 6, NAVY, -140, -40, inward=False)
    draw_arc_text(cx, cy, 238, "DAY 1", 6, NAVY, 120, 60, inward=True)

    # ---- big eighth note in the middle of the seal
    # head (tilted ellipse), stem up on the right, flag curving right-down
    draw_ellipse_filled(520, 470, 46, 32, -18, NAVY)
    fill_rect(556, 288, 570, 468, NAVY)
    draw_bezier_thick((563, 288), (648, 300), (622, 388), NAVY, 11)

    # ---- small ribbon across the lower part of the seal
    ry0, ry1 = 575, 605
    # folded ribbon tails
    for (x0, x1, sgn) in ((352, 382, -1), (642, 672, 1)):
        # tail triangle pointing outward
        for yy in range(ry0, ry1 + 1):
            span = (yy - ry0) // 2
            if sgn < 0:
                fill_rect(x0 - span, yy, x1, yy, GOLD_DARK)
            else:
                fill_rect(x0, yy, x1 + span, yy, GOLD_DARK)
    fill_rect(372, ry0, 652, ry1, NAVY_DEEP)
    draw_line(372, ry0, 652, ry0, GOLD_BRIGHT, 2)
    draw_line(372, ry1, 652, ry1, GOLD_BRIGHT, 2)
    draw_text_centered(cx, 581, "SOUNDCHECK", 3, GOLD_BRIGHT)
    # microtext under the ribbon
    draw_text_centered(cx, 616, "SOULBOUND", 2, NAVY)

    # ---- detail strip below the seal: three rows, label over big value
    # 1. NAME
    draw_text_centered(cx, 758, "NAME", 2, GOLD)
    draw_text_centered(cx, 776, "zm1119.ai", 5, CREAM)
    # 2. PRELUDE PASS
    draw_text_centered(cx, 820, "PRELUDE PASS", 2, GOLD)
    draw_text_centered(cx, 838, "#1000", 5, CREAM)
    # 3. MELODY
    draw_text_centered(cx, 882, "MELODY \u2014 8 NOTES", 2, GOLD)
    draw_text_centered(cx, 900, "G5 E5 C4 D4 C4 E5 A5 A4", 4, CREAM)

    # mini staff under the melody: 5 lines, 8 note heads by pitch height
    staff_top = 936          # F5 line
    step = 3.5               # px per diatonic step (line spacing 7)
    # diatonic index: C=0 D=1 E=2 F=3 G=4 A=5 B=6, value = octave*7 + index
    notes = [("G5", 39, 0.5), ("E5", 37, 0.5), ("C4", 28, 1.0),
             ("D4", 29, 0.5), ("C4", 28, 0.5), ("E5", 37, 1.0),
             ("A5", 40, 0.5), ("A4", 33, 0.5)]
    x0 = 372
    dx = 40
    # staff lines
    for k in range(5):
        draw_line(350, staff_top + k * 7, 674, staff_top + k * 7, GOLD_BRIGHT, 2)
    for i, (_name, pos, beats) in enumerate(notes):
        nx = x0 + i * dx
        ny = staff_top + (38 - pos) * step
        if pos == 28:  # C4 sits below the staff: ledger line through head
            draw_line(nx - 13, int(round(ny)), nx + 13, int(round(ny)),
                      GOLD_BRIGHT, 2)
        draw_ellipse_filled(nx, int(round(ny)), 10, 7, -12, CREAM,
                            outline=(beats == 0.5))

    # ---- bottom microtext
    draw_text_centered(cx, 978, "RHAPSODY NO. 1 \u00b7 BNB CHAIN \u00b7 SOULBOUND FOREVER",
                       2, GOLD)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    draw()
    data = encode_png()
    parent = os.path.dirname(out)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(out, "wb") as f:
        f.write(data)
    os.chmod(out, 0o644)
    return 0


if __name__ == "__main__":
    sys.exit(main())
