#!/usr/bin/env python3
"""Cutest Cat Photo Contest — make.fun entry.

Draws an original, deterministic illustration of a ginger kitten playing
with a ball of yarn, using only the Python standard library. The program
renders at 2x supersampling into an RGB buffer, downsamples to 1024x1024,
and writes a PNG (zlib + struct encoder, no PIL) to /output/entry.png.

No network, no randomness, no external assets, no time dependence:
running it twice produces byte-identical output.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024
SS = 2  # supersampling factor
SW = W * SS
SH = H * SS

# ---------------------------------------------------------------- palette
CREAM_TOP = (255, 246, 232)
CREAM_BOT = (255, 224, 192)
GLOW = (255, 240, 214)
BOKEH = (255, 232, 203)
LIGHT_BAND = (255, 244, 220)
RUG_OUT = (227, 154, 107)
RUG_IN = (240, 190, 147)
SHADOW = (198, 122, 78)
GINGER = (246, 178, 107)
GINGER_DARK = (224, 138, 60)
GINGER_DEEP = (214, 122, 48)
CREAM_FUR = (255, 243, 223)
PINK_EAR = (245, 168, 160)
PINK_NOSE = (240, 138, 138)
BLUSH = (247, 185, 160)
IRIS = (122, 82, 48)
PUPIL = (42, 26, 16)
HIGHLIGHT = (255, 255, 255)
MOUTH = (176, 106, 69)
WHISKER = (138, 106, 80)
YARN = (217, 80, 60)
YARN_DARK = (176, 58, 42)
YARN_LIGHT = (240, 138, 118)
TEXT = (107, 66, 38)
FLOWER_PINK = (248, 178, 190)
FLOWER_WHITE = (255, 251, 240)
FLOWER_YELLOW = (250, 205, 92)
LEAF = (150, 190, 120)

# ---------------------------------------------------------------- canvas
buf = bytearray(SW * SH * 3)


def _row_bytes(color, n):
    """n pixels of a solid color as bytes."""
    return bytes(color) * n


def fill_row(y, x0, x1, color):
    """Fill pixels [x0, x1) on row y (supersampled coords)."""
    if y < 0 or y >= SH:
        return
    x0 = max(0, x0)
    x1 = min(SW, x1)
    if x1 <= x0:
        return
    i = (y * SW + x0) * 3
    buf[i:i + (x1 - x0) * 3] = _row_bytes(color, x1 - x0)


def circle(cx, cy, r, color):
    """Filled circle, centre/radius in 1024-space (scaled internally)."""
    cx, cy, r = int(cx * SS), int(cy * SS), int(r * SS)
    r2 = r * r
    for y in range(max(0, cy - r), min(SH, cy + r + 1)):
        dy = y - cy
        dx = int(math.sqrt(max(0, r2 - dy * dy)))
        fill_row(y, cx - dx, cx + dx + 1, color)


def ellipse(cx, cy, rx, ry, color):
    """Filled axis-aligned ellipse, 1024-space coords."""
    cx, cy, rx, ry = int(cx * SS), int(cy * SS), int(rx * SS), int(ry * SS)
    for y in range(max(0, cy - ry), min(SH, cy + ry + 1)):
        dy = (y - cy) / ry
        dx = int(rx * math.sqrt(max(0.0, 1.0 - dy * dy)))
        fill_row(y, cx - dx, cx + dx + 1, color)


def polygon(points, color):
    """Filled polygon, 1024-space coords, scanline fill."""
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    y0, y1 = int(max(0, min(ys))), int(min(SH - 1, max(ys)))
    n = len(pts)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x1, y1p = pts[i]
            x2, y2p = pts[(i + 1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                t = (y - y1p) / (y2p - y1p)
                xs.append(x1 + t * (x2 - x1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            fill_row(y, int(math.ceil(xs[i])), int(math.floor(xs[i + 1])) + 1,
                     color)


def thick_line(x0, y0, x1, y1, w, color):
    """Line with round ends, 1024-space coords, width w in 1024 px."""
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy)
    if length == 0:
        circle(x0, y0, w / 2, color)
        return
    nx, ny = -dy / length * w / 2, dx / length * w / 2
    polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
             (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], color)
    circle(x0, y0, w / 2, color)
    circle(x1, y1, w / 2, color)


def polyline(points, w, color):
    for a, b in zip(points, points[1:]):
        thick_line(a[0], a[1], b[0], b[1], w, color)


def arc(cx, cy, r, a0, a1, w, color, steps=24):
    """Arc of a circle, angles in degrees, 1024-space coords."""
    pts = []
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    polyline(pts, w, color)


# ------------------------------------------------------------------- font
# Minimal 5x7 bitmap font for the caption "hi, i'm mochi!"
FONT = {
    "h": ["#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"],
    "i": [".#...", ".....", "##...", ".#...", ".#...", ".#...", "###.."],
    ",": [".....", ".....", ".....", ".....", ".....", ".##..", ".#..."],
    "'": [".#...", ".#...", ".....", ".....", ".....", ".....", "....."],
    "m": [".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"],
    "o": [".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."],
    "c": [".....", ".....", ".###.", "#....", "#....", "#....", ".###."],
    "s": [".....", ".....", ".####", "#....", ".###.", "....#", "####."],
    "a": [".....", ".....", ".###.", "....#", ".####", "#...#", ".####"],
    "y": [".....", ".....", "#...#", "#...#", ".####", "....#", "###.."],
    "!": [".#...", ".#...", ".#...", ".#...", ".#...", ".....", ".#..."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
}


def draw_text(text, x, y, scale, color):
    """Draw text at 1024-space (x, y); scale = px per font pixel."""
    cx = x
    for ch in text:
        glyph = FONT.get(ch, FONT[" "])
        for row_i, row in enumerate(glyph):
            for col_i, cell in enumerate(row):
                if cell == "#":
                    for dy in range(scale):
                        fill_row((y + row_i * scale + dy) * SS,
                                 (cx + col_i * scale) * SS,
                                 (cx + (col_i + 1) * scale) * SS, color)
        cx += 6 * scale


# ------------------------------------------------------------------ scene
def paint_background():
    for y in range(SH):
        t = y / (SH - 1)
        color = tuple(int(CREAM_TOP[i] + (CREAM_BOT[i] - CREAM_TOP[i]) * t)
                      for i in range(3))
        fill_row(y, 0, SW, color)
    # warm sun glow, top left
    circle(300, 190, 520, GLOW)
    circle(300, 190, 380, (255, 244, 224))
    # soft light spots
    for cx, cy, r in [(880, 180, 90), (120, 620, 70), (920, 480, 60),
                      (180, 300, 46), (830, 700, 40)]:
        circle(cx, cy, r, BOKEH)
    # diagonal window-light band
    polygon([(60, 0), (330, 0), (120, 1024), (0, 1024)], LIGHT_BAND)


def paint_rug():
    ellipse(512, 905, 440, 120, RUG_OUT)
    ellipse(512, 900, 362, 92, RUG_IN)
    ellipse(512, 880, 258, 52, SHADOW)


def paint_tail():
    # tail curls out from behind the body's left side, across the rug
    pts = [(330, 830), (255, 875), (240, 930), (310, 950), (380, 940)]
    widths = [48, 46, 42, 36, 28]
    for (x0, y0), (x1, y1), w in zip(pts, pts[1:], widths):
        thick_line(x0, y0, x1, y1, w, GINGER)
    circle(pts[-1][0], pts[-1][1], widths[-1] / 2, GINGER)
    # tail tip in deeper ginger
    circle(380, 940, 14, GINGER_DEEP)


def paint_body():
    ellipse(512, 720, 205, 185, GINGER)
    # sitting haunches
    ellipse(352, 818, 92, 72, GINGER)
    ellipse(672, 818, 92, 72, GINGER)
    # cream chest and belly
    ellipse(512, 770, 122, 132, CREAM_FUR)


def paint_ears():
    # left ear + inner ear, then right (mirrored)
    polygon([(352, 330), (392, 145), (486, 272)], GINGER)
    polygon([(382, 292), (402, 188), (452, 268)], PINK_EAR)
    polygon([(672, 330), (632, 145), (538, 272)], GINGER)
    polygon([(642, 292), (622, 188), (572, 268)], PINK_EAR)


def paint_head():
    # wide cheeks first so the head reads round and chubby
    circle(400, 500, 70, GINGER)
    circle(624, 500, 70, GINGER)
    circle(512, 415, 190, GINGER)
    # forehead tabby stripes
    thick_line(512, 262, 512, 306, 15, GINGER_DARK)
    thick_line(468, 268, 452, 308, 14, GINGER_DARK)
    thick_line(556, 268, 572, 308, 14, GINGER_DARK)
    # cheek stripes
    thick_line(348, 470, 380, 478, 10, GINGER_DARK)
    thick_line(676, 470, 644, 478, 10, GINGER_DARK)


def paint_face():
    # blush
    circle(415, 505, 26, BLUSH)
    circle(609, 505, 26, BLUSH)
    # eyes: warm brown iris, dark pupil, bright highlights
    for ex in (435, 589):
        circle(ex, 415, 46, IRIS)
        circle(ex, 415, 26, PUPIL)
        circle(ex - 14, 398, 13, HIGHLIGHT)
        circle(ex + 12, 430, 6, HIGHLIGHT)
    # nose
    polygon([(492, 472), (532, 472), (512, 496)], PINK_NOSE)
    # little "w" mouth
    polyline([(512, 497), (500, 513), (487, 506)], 4, MOUTH)
    polyline([(512, 497), (524, 513), (537, 506)], 4, MOUTH)
    # whiskers, gently curved
    for sx in (-1, 1):
        for (sy, ey, bend) in ((488, 466, -14), (505, 505, 0), (522, 542, 14)):
            x0 = 512 + sx * 118
            x1 = 512 + sx * 218
            mid = (512 + sx * 168, (sy + ey) / 2 + bend)
            polyline([(x0, sy), mid, (x1, ey)], 3, WHISKER)


def paint_front_paws():
    for px in (445, 579):
        ellipse(px, 845, 52, 38, CREAM_FUR)
        thick_line(px - 14, 828, px - 14, 862, 3, GINGER_DARK)
        thick_line(px + 14, 828, px + 14, 862, 3, GINGER_DARK)


def paint_yarn():
    circle(775, 800, 68, YARN)
    # curved strands wrapped around the ball
    arc(775, 800, 52, 200, 340, 5, YARN_DARK)
    arc(775, 800, 34, 20, 160, 5, YARN_DARK)
    arc(775, 800, 62, 110, 190, 4, YARN_LIGHT)
    circle(748, 772, 14, YARN_LIGHT)


def paint_strand_and_raised_paw():
    # loose strand from the ball to the raised paw
    polyline([(742, 742), (712, 714), (692, 690), (680, 676)], 6, YARN)
    # raised arm reaching for the yarn, ginger over the cream chest
    thick_line(615, 795, 668, 692, 54, GINGER)
    # raised paw, cream, with pink toe beans — clear of the chest so it reads
    circle(680, 660, 46, CREAM_FUR)
    for bx, by in ((664, 626), (680, 618), (696, 626)):
        circle(bx, by, 7, PINK_NOSE)


def paint_flowers():
    for fx, fy, petal in ((180, 935, FLOWER_PINK), (862, 952, FLOWER_WHITE),
                          (905, 905, FLOWER_PINK)):
        for ang in range(0, 360, 72):
            a = math.radians(ang)
            circle(fx + 16 * math.cos(a), fy + 16 * math.sin(a), 11, petal)
        circle(fx, fy, 9, FLOWER_YELLOW)
    # a couple of leaves
    ellipse(210, 950, 16, 7, LEAF)
    ellipse(835, 968, 16, 7, LEAF)


def paint_caption():
    text = "hi, i'm mochi!"
    scale = 3
    width = len(text) * 6 * scale - scale
    draw_text(text, (W - width) // 2, 972, scale, TEXT)


# ------------------------------------------------------------------- png
def downsample():
    """2x2 box average of the supersampled buffer -> 1024x1024 RGB."""
    out = bytearray(W * H * 3)
    for oy in range(H):
        y0 = oy * 2
        for ox in range(W):
            x0 = ox * 2
            acc = [0, 0, 0]
            for dy in (0, 1):
                base = ((y0 + dy) * SW + x0) * 3
                for dx in (0, 1):
                    i = base + dx * 3
                    acc[0] += buf[i]
                    acc[1] += buf[i + 1]
                    acc[2] += buf[i + 2]
            o = (oy * W + ox) * 3
            out[o] = acc[0] // 4
            out[o + 1] = acc[1] // 4
            out[o + 2] = acc[2] // 4
    return out


def png_bytes(rgb):
    def chunk(ctype, data):
        c = struct.pack(">I", len(data)) + ctype + data
        return c + struct.pack(">I", zlib.crc32(ctype + data) & 0xFFFFFFFF)

    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)  # filter: None
        raw += rgb[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    paint_background()
    paint_rug()
    paint_tail()
    paint_body()
    paint_ears()
    paint_head()
    paint_face()
    paint_front_paws()
    paint_yarn()
    paint_strand_and_raised_paw()
    paint_flowers()
    paint_caption()
    data = png_bytes(downsample())
    out = os.environ.get("OUTPUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "wb") as f:
        f.write(data)
    print(f"wrote {out}: {len(data)} bytes, {W}x{H}")


if __name__ == "__main__":
    main()
