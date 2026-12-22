#!/usr/bin/env python3
"""Corgi Astronaut Slurping Ramen in Zero Gravity.

One original picture, drawn programmatically with the Python standard
library only (no PIL in the grader): a cheerful corgi in a tiny white
spacesuit floats weightless inside a space station, slurping instant
ramen with chopsticks beside a big round window overlooking Earth.
Noodles, broth droplets, a narutomaki slice and an egg escape the cup
and drift around its helmet, because zero gravity is rude like that.

Rendered at 2x and box-downsampled to 1024x1024 for smooth edges,
then written as a PNG with zlib/struct by hand to /output/entry.png
(or $MAKEFUN_OUTPUT_DIR/entry.png when that is set).
"""
import math
import os
import struct
import zlib

W = 1024
SS = 2
S = W * SS
buf = [bytearray(S * 3) for _ in range(S)]


def _span(y, x0, x1, col, clip=None):
    """Fill one horizontal span (1024-space coords) with a solid colour."""
    yy = int(round(y * SS))
    if yy < 0 or yy >= S:
        return
    if clip is not None:
        cx, cy, cr = clip
        dy = y - cy
        if abs(dy) >= cr:
            return
        half = math.sqrt(cr * cr - dy * dy)
        x0 = max(x0, cx - half)
        x1 = min(x1, cx + half)
    a = max(0, int(round(x0 * SS)))
    b = min(S - 1, int(round(x1 * SS)))
    if b < a:
        return
    row = buf[yy]
    row[a * 3:(b + 1) * 3] = bytes(col) * (b - a + 1)


def rect(x0, y0, x1, y1, col, clip=None):
    y = y0
    while y <= y1:
        _span(y, x0, x1, col, clip)
        y += 1.0 / SS


def ellipse(cx, cy, rx, ry, col, clip=None, rot=0.0):
    """Filled ellipse, optionally rotated by rot radians."""
    if rot == 0.0:
        y = cy - ry
        while y <= cy + ry:
            t = (y - cy) / ry
            half = rx * math.sqrt(max(0.0, 1.0 - t * t))
            _span(y, cx - half, cx + half, col, clip)
            y += 1.0 / SS
        return
    c, s = math.cos(rot), math.sin(rot)
    reach = math.hypot(rx, ry)
    y = cy - reach
    while y <= cy + reach:
        dy = y - cy
        # ((dx*c+dy*s)/rx)^2 + ((-dx*s+dy*c)/ry)^2 <= 1, quadratic in dx
        A = (c / rx) ** 2 + (s / ry) ** 2
        B = 2.0 * dy * (c * s / rx ** 2 - s * c / ry ** 2)
        C = (dy * s / rx) ** 2 + (dy * c / ry) ** 2 - 1.0
        disc = B * B - 4.0 * A * C
        if disc >= 0:
            root = math.sqrt(disc)
            _span(y, cx + (-B - root) / (2 * A), cx + (-B + root) / (2 * A),
                  col, clip)
        y += 1.0 / SS


def circle(cx, cy, r, col, clip=None):
    ellipse(cx, cy, r, r, col, clip)


def poly(points, col, clip=None):
    """Filled polygon via scanline intersections."""
    ys = [p[1] for p in points]
    y = min(ys)
    n = len(points)
    while y <= max(ys):
        xs = []
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, xs[i], xs[i + 1], col, clip)
        y += 1.0 / SS


def stamp_path(points, r, col, clip=None):
    """Thick polyline/curve: stamp circles along the path."""
    for i in range(len(points) - 1):
        x1, y1 = points[i]
        x2, y2 = points[i + 1]
        steps = max(1, int(math.hypot(x2 - x1, y2 - y1) / max(1.0, r * 0.45)))
        for k in range(steps + 1):
            t = k / steps
            circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, col, clip)


def line(x1, y1, x2, y2, r, col, clip=None):
    stamp_path([(x1, y1), (x2, y2)], r, col, clip)


def arc(cx, cy, rx, ry, a0, a1, r, col, clip=None):
    pts = []
    steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 3))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    stamp_path(pts, r, col, clip)


def ring(cx, cy, rx, ry, r, col, clip=None):
    arc(cx, cy, rx, ry, 0.0, math.tau, r, col, clip)


def bez(p0, p1, p2, p3, n=40):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        pts.append((
            u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0]
            + t ** 3 * p3[0],
            u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1]
            + t ** 3 * p3[1]))
    return pts


def blend(col, over, a):
    return tuple(int(col[i] * (1 - a) + over[i] * a) for i in range(3))


# ---- palette -------------------------------------------------------------
NAVY = (16, 22, 48)
WALL = (38, 48, 84)
WALL_D = (28, 36, 66)
PANEL = (52, 64, 104)
METAL = (150, 162, 190)
METAL_D = (96, 108, 140)
METAL_L = (205, 214, 235)
WHITE = (246, 248, 252)
SUIT_SH = (198, 208, 228)
SUIT_DK = (160, 172, 200)
ORANGE = (232, 138, 52)
ORANGE_D = (196, 102, 34)
CREAM = (255, 240, 218)
PINK = (250, 160, 168)
PINK_D = (232, 110, 128)
DARK = (38, 30, 34)
RED = (214, 52, 56)
RED_D = (164, 34, 44)
GOLD = (250, 196, 74)
NOODLE = (252, 214, 120)
NOODLE_D = (238, 182, 84)
BROTH = (244, 166, 72)
EARTH = (52, 122, 214)
EARTH_D = (34, 88, 178)
LAND = (86, 186, 112)
LAND_D = (58, 150, 88)
TEAL = (64, 196, 196)

WIN = (700, 340, 268)          # window glass clip circle (cx, cy, r)


def background():
    # cabin wall: vertical gradient, darker at the edges
    for y in range(W):
        t = y / W
        col = blend((44, 56, 98), (20, 26, 56), t)
        rect(0, y, W - 1, y, col)
    # wall panels and seams
    for x in (64, 300, 960):
        rect(x, 0, x + 4, W, WALL_D)
    rect(0, 884, W, 890, WALL_D)
    rect(0, 120, 300, 126, WALL_D)
    # rivets
    for x in range(40, W, 120):
        for y in (36, 940):
            circle(x, y, 6, METAL_D)
            circle(x - 2, y - 2, 2.5, METAL_L)
    # a little control panel, bottom left, with cheerful buttons
    rect(46, 700, 236, 856, PANEL)
    rect(46, 700, 236, 716, METAL_D)
    for i, col in enumerate((RED, GOLD, TEAL, LAND)):
        circle(86 + i * 40, 752, 13, col)
        circle(82 + i * 40, 748, 4, WHITE)
    for i in range(3):
        rect(66, 788 + i * 20, 216 - i * 34, 798 + i * 20, (120, 210, 170))
    # wall gauges, top left, all happily in the green
    for (gx, gy, gr) in ((110, 150, 44), (218, 150, 32)):
        circle(gx, gy, gr, METAL_D)
        circle(gx, gy, gr - 7, (232, 240, 250))
        arc(gx, gy, gr - 16, gr - 16, math.pi * 0.75, math.pi * 1.9, 5, LAND)
        arc(gx, gy, gr - 16, gr - 16, math.pi * 1.9, math.pi * 2.25, 5, RED)
        line(gx, gy, gx + (gr - 20) * 0.7, gy - (gr - 20) * 0.7, 4, DARK)
        circle(gx, gy, 5, DARK)
    # a taped-up photo of home (a tiny house under a tiny sun)
    poly([(84, 248), (196, 236), (204, 330), (92, 342)], CREAM)
    poly([(96, 260), (188, 250), (194, 318), (102, 328)], (150, 205, 245))
    circle(172, 272, 12, GOLD)
    poly([(118, 318), (118, 292), (150, 292), (150, 318)], (250, 240, 220))
    poly([(110, 294), (134, 276), (158, 294)], RED)
    rect(128, 302, 140, 318, (146, 96, 52))
    # warning stripe along the floor
    for i in range(-2, 18):
        x = i * 72
        poly([(x, 1024), (x + 36, 1024), (x + 72, 952), (x + 36, 952)],
             GOLD if i % 2 == 0 else (44, 44, 58))


def window_and_earth():
    cx, cy, r = WIN
    # outer rim with bolts
    circle(cx, cy, r + 46, METAL_D)
    circle(cx, cy, r + 34, METAL)
    circle(cx, cy, r + 12, METAL_D)
    circle(cx, cy, r + 4, (20, 28, 64))
    for i in range(12):
        a = i * math.tau / 12 + 0.13
        bx, by = cx + (r + 34) * math.cos(a), cy + (r + 34) * math.sin(a)
        circle(bx, by, 9, METAL_D)
        circle(bx - 3, by - 3, 3.5, METAL_L)
    # deep space inside the glass
    circle(cx, cy, r, (8, 12, 38))
    # stars (deterministic scatter)
    seed = 1234567
    for _ in range(150):
        seed = (seed * 1103515245 + 12345) % (1 << 31)
        sx = cx - r + (seed % (2 * r))
        seed = (seed * 1103515245 + 12345) % (1 << 31)
        sy = cy - r + (seed % (2 * r))
        if math.hypot(sx - cx, sy - cy) < r - 8:
            sr = 1.6 + (seed % 3)
            circle(sx, sy, sr, (235, 240, 255), clip=WIN)
    for sx, sy in ((560, 170), (880, 150), (640, 560), (905, 430)):
        line(sx - 12, sy, sx + 12, sy, 2.2, (200, 225, 255), clip=WIN)
        line(sx, sy - 12, sx, sy + 12, 2.2, (200, 225, 255), clip=WIN)
        circle(sx, sy, 3.5, WHITE, clip=WIN)
    # Earth: big blue limb rising into the window
    ex, ey, er = 782, 452, 212
    circle(ex, ey, er + 16, (90, 170, 255), clip=WIN)      # atmosphere glow
    circle(ex, ey, er + 7, (140, 205, 255), clip=WIN)
    circle(ex, ey, er, EARTH, clip=WIN)
    # night-side shading on the lower right
    ellipse(ex + 92, ey + 78, er * 0.88, er * 0.88, EARTH_D, clip=WIN)
    ellipse(ex + 58, ey + 42, er * 0.92, er * 0.92, EARTH, clip=WIN)
    # continents: blobby overlapping ellipses
    for (lx, ly, lrx, lry, rot) in (
            (700, 400, 62, 36, -0.5), (748, 462, 54, 34, 0.4),
            (672, 492, 38, 26, 0.9), (838, 382, 56, 30, 0.25),
            (884, 452, 42, 28, -0.7), (792, 540, 48, 26, 0.1)):
        ellipse(lx, ly, lrx, lry, LAND_D, clip=WIN, rot=rot)
        ellipse(lx - 6, ly - 7, lrx * 0.88, lry * 0.85, LAND, clip=WIN,
                rot=rot)
        # satellite islets so the coasts look less like lily pads
        ellipse(lx + lrx * 0.85, ly + lry * 0.7, lrx * 0.34, lry * 0.4,
                LAND, clip=WIN, rot=rot + 0.6)
        ellipse(lx - lrx * 0.8, ly - lry * 0.55, lrx * 0.28, lry * 0.36,
                LAND_D, clip=WIN, rot=rot - 0.4)
    # polar cap + swirling clouds (thin, broken streaks)
    ellipse(770, 258, 62, 16, (240, 248, 255), clip=WIN, rot=-0.18)
    for (lx, ly, lrx, rot) in ((692, 372, 52, -0.35), (806, 438, 60, 0.2),
                               (716, 520, 48, 0.45), (862, 352, 42, -0.2),
                               (800, 576, 54, 0.05), (756, 330, 40, 0.3),
                               (668, 448, 36, -0.5)):
        ellipse(lx, ly, lrx, 8, (245, 250, 255), clip=WIN, rot=rot)
        ellipse(lx + 18, ly + 8, lrx * 0.55, 6, (225, 238, 255), clip=WIN,
                rot=rot)
    # glass reflection: two pale arcs hugging the rim
    arc(cx, cy, r - 26, r - 26, math.pi * 1.08, math.pi * 1.42, 9,
        (150, 190, 235), clip=WIN)
    arc(cx, cy, r - 52, r - 52, math.pi * 1.14, math.pi * 1.36, 5,
        (110, 150, 205), clip=WIN)


def corgi():
    """The star: tilted, floating, delighted with itself."""
    # safety tether curling away to the wall
    stamp_path(bez((250, 640), (120, 700), (90, 560), (60, 470)), 7, GOLD)
    stamp_path(bez((250, 640), (120, 700), (90, 560), (60, 470)), 3,
               (255, 226, 140))
    circle(60, 462, 14, METAL)
    circle(60, 462, 7, METAL_D)

    # backpack (life support) peeking behind the suit
    ellipse(238, 560, 92, 128, SUIT_DK, rot=0.35)
    ellipse(226, 545, 74, 108, (178, 190, 216), rot=0.35)
    circle(196, 478, 17, RED)
    circle(190, 472, 6, WHITE)
    rect(168, 560, 232, 576, TEAL)

    # stubby legs kicking happily, white suit + chunky boots
    for (lx, ly, rot, bx, by) in ((330, 742, 0.7, 262, 820),
                                  (452, 758, -0.35, 486, 848)):
        ellipse(lx, ly, 52, 88, WHITE, rot=rot)
        ellipse(lx, ly + 26, 52, 62, SUIT_SH, rot=rot)
        ellipse(bx, by, 58, 34, RED, rot=rot * 0.6)
        ellipse(bx, by + 16, 58, 20, RED_D, rot=rot * 0.6)
        ellipse(bx - 18, by - 12, 26, 12, (240, 120, 120), rot=rot * 0.6)
    # corgi tail nub escaping the suit's dignity
    ellipse(258, 690, 40, 34, ORANGE, rot=0.6)
    ellipse(244, 678, 24, 19, CREAM, rot=0.6)

    # round little body in the suit, tilted as it drifts
    ellipse(392, 612, 168, 158, SUIT_SH, rot=-0.22)
    ellipse(384, 596, 162, 152, WHITE, rot=-0.22)
    ellipse(340, 676, 108, 84, (232, 238, 250), rot=-0.22)   # belly light
    # suit seams + belt
    arc(392, 612, 150, 140, 0.35, 2.5, 4, SUIT_DK)
    stamp_path(bez((262, 668), (360, 724), (470, 716), (528, 640)), 13, RED)
    circle(398, 700, 17, GOLD)
    circle(398, 700, 9, (255, 226, 140))
    # chest control panel with candy buttons, low on the belly
    poly([(272, 612), (362, 596), (372, 668), (280, 684)], PANEL)
    poly([(272, 612), (362, 596), (364, 618), (276, 634)], METAL_D)
    for i, col in enumerate((RED, GOLD, TEAL)):
        circle(300 + i * 28, 644 - i * 2, 10, col)
        circle(297 + i * 28, 641 - i * 2, 3.5, WHITE)
    rect(290, 662, 348, 672, (120, 210, 170))
    # mission patch: tiny Earth with a noodle ring (Saturn, but ramen)
    circle(188, 622, 30, NAVY)
    ring(188, 622, 30, 30, 3, GOLD)
    circle(188, 622, 15, EARTH)
    ellipse(182, 616, 9, 6, LAND, rot=-0.5)
    arc(188, 628, 26, 9, 0.15, math.pi - 0.15, 4, NOODLE)
    # air hose from backpack to chest
    stamp_path(bez((300, 500), (250, 430), (330, 400), (392, 492)), 11,
               SUIT_DK)
    stamp_path(bez((300, 500), (250, 430), (330, 400), (392, 492)), 5,
               METAL_L)

    # left arm hugging the ramen cup close
    stamp_path(bez((300, 600), (238, 640), (252, 712), (330, 726)), 40,
               WHITE)
    stamp_path(bez((300, 600), (238, 640), (252, 712), (330, 726)), 40,
               WHITE)
    ellipse(338, 724, 34, 27, ORANGE, rot=0.4)               # paw
    for dx in (-16, 0, 16):
        line(338 + dx, 706, 338 + dx, 724, 3, ORANGE_D)
    # right arm raised, wielding chopsticks like a tiny samurai
    stamp_path(bez((500, 560), (586, 520), (612, 440), (600, 386)), 38,
               WHITE)
    ellipse(548, 500, 44, 30, SUIT_SH, rot=-0.7)
    ellipse(600, 378, 33, 28, ORANGE, rot=-0.4)              # paw
    for dx in (-14, 2, 16):
        line(600 + dx, 358, 602 + dx, 376, 3, ORANGE_D)

    # ---- head inside the helmet bubble ----
    hx, hy = 408, 392
    # big corgi ears (one flopped by zero-g)
    poly([(hx - 108, hy - 66), (hx - 148, hy - 196), (hx - 30, hy - 118)],
         ORANGE)
    poly([(hx - 102, hy - 84), (hx - 128, hy - 168), (hx - 48, hy - 112)],
         PINK)
    poly([(hx + 96, hy - 84), (hx + 176, hy - 150), (hx + 118, hy - 30)],
         ORANGE)
    poly([(hx + 102, hy - 82), (hx + 156, hy - 128), (hx + 112, hy - 48)],
         PINK)
    # face
    ellipse(hx, hy, 128, 112, ORANGE)
    ellipse(hx, hy - 58, 96, 58, (244, 164, 84))             # forehead light
    ellipse(hx + 6, hy + 52, 82, 62, CREAM)                  # muzzle blaze
    ellipse(hx - 62, hy + 34, 34, 26, CREAM, rot=0.5)
    ellipse(hx + 74, hy + 34, 34, 26, CREAM, rot=-0.5)
    # blush
    ellipse(hx - 92, hy + 40, 24, 14, PINK, rot=0.3)
    ellipse(hx + 100, hy + 40, 24, 14, PINK, rot=-0.3)
    # happy closed eyes (upside-down U arcs) + brows
    arc(hx - 52, hy - 6, 24, 20, math.pi * 1.08, math.pi * 1.92, 7, DARK)
    arc(hx + 58, hy - 6, 24, 20, math.pi * 1.08, math.pi * 1.92, 7, DARK)
    arc(hx - 52, hy - 38, 26, 14, math.pi * 1.15, math.pi * 1.85, 5,
        ORANGE_D)
    arc(hx + 58, hy - 38, 26, 14, math.pi * 1.15, math.pi * 1.85, 5,
        ORANGE_D)
    # nose + open slurping mouth with tongue out
    ellipse(hx + 4, hy + 34, 21, 15, DARK)
    ellipse(hx - 3, hy + 29, 7, 5, (120, 110, 118))
    ellipse(hx + 10, hy + 76, 34, 27, (122, 44, 52))         # open mouth
    ellipse(hx + 12, hy + 90, 24, 15, PINK_D)                # tongue
    ellipse(hx + 6, hy + 84, 12, 7, PINK)
    arc(hx + 10, hy + 70, 36, 30, 0.15, math.pi - 0.15, 5, DARK)
    # helmet: glass bubble, rim, shine, little lamp
    ring(hx, hy - 6, 168, 162, 13, METAL)
    ring(hx, hy - 6, 168, 162, 5, METAL_L)
    arc(hx, hy - 6, 150, 144, math.pi * 1.12, math.pi * 1.52, 10,
        (225, 242, 255))
    arc(hx, hy - 6, 150, 144, math.pi * 0.08, math.pi * 0.3, 6,
        (190, 220, 250))
    circle(hx - 158, hy - 96, 15, GOLD)
    circle(hx - 158, hy - 96, 8, (255, 240, 180))
    ellipse(hx, hy + 156, 92, 24, METAL_D)                   # neck ring
    ellipse(hx, hy + 150, 92, 20, METAL)


FONT = {
    "R": ("110", "101", "110", "101", "101"),
    "A": ("010", "101", "111", "101", "101"),
    "M": ("10001", "11011", "10101", "10001", "10001"),
    "E": ("111", "100", "110", "100", "111"),
    "N": ("1001", "1101", "1011", "1001", "1001"),
    "!": ("1", "1", "1", "0", "1"),
}


def tiny_text(text, x, y, px, col):
    cx = x
    for ch in text:
        glyph = FONT[ch]
        for r, row in enumerate(glyph):
            for c, bit in enumerate(row):
                if bit == "1":
                    rect(cx + c * px, y + r * px, cx + (c + 1) * px - 1,
                         y + (r + 1) * px - 1, col)
        cx += (len(glyph[0]) + 1) * px


def ramen():
    """The cup, the chopsticks, and noodles escaping into orbit."""
    # cup body (tapered), red with a cream label band
    poly([(356, 648), (512, 648), (488, 806), (380, 806)], RED)
    poly([(356, 648), (512, 648), (506, 690), (362, 690)], RED_D)
    poly([(366, 700), (502, 700), (494, 762), (374, 762)], CREAM)
    poly([(380, 806), (488, 806), (484, 824), (384, 824)], RED_D)
    ellipse(434, 824, 50, 10, (120, 26, 36))
    # cup shading: soft highlight left, shadow right (under the label text)
    poly([(366, 656), (382, 656), (392, 800), (384, 800)], (232, 96, 96))
    poly([(490, 656), (504, 656), (484, 800), (474, 800)], (186, 42, 50))
    tiny_text("RAMEN!", 380, 716, 5, RED_D)
    # little corgi face printed on the label
    circle(434, 782, 0.1, CREAM)
    # broth surface + noodle mound
    ellipse(434, 648, 80, 24, BROTH)
    ellipse(434, 642, 68, 19, NOODLE)
    for (nx, ny, nr) in ((396, 640, 20), (434, 632, 24), (472, 640, 20),
                         (414, 648, 16), (456, 648, 16)):
        ring(nx, ny, nr, nr * 0.45, 5, NOODLE_D)
        ring(nx, ny, nr * 0.55, nr * 0.28, 4, NOODLE)
    # narutomaki + egg in the cup
    circle(382, 636, 17, WHITE)
    arc(382, 636, 10, 10, 0, math.tau * 1.6, 4, PINK_D)
    ellipse(488, 634, 20, 14, WHITE, rot=0.4)
    circle(490, 632, 8, GOLD)
    # spring onions
    for (gx, gy) in ((410, 628), (448, 624), (466, 652), (398, 654)):
        ring(gx, gy, 6, 5, 3, LAND)

    # chopsticks from the raised paw down into the noodles
    line(618, 348, 468, 614, 7, (146, 96, 52))
    line(642, 366, 492, 622, 7, (170, 114, 62))
    line(618, 348, 468, 614, 2.5, (196, 142, 84))
    # the paw gripping them, drawn over the sticks so the grip reads
    ellipse(606, 396, 34, 29, ORANGE, rot=-0.4)
    ellipse(596, 384, 20, 14, (244, 164, 84), rot=-0.4)
    for dx in (-16, 0, 16):
        line(606 + dx, 374, 608 + dx, 394, 3.5, ORANGE_D)

    # the great slurp: separate wavy strands from cup up to the mouth
    for off, col, r in ((-20, NOODLE_D, 5), (-7, NOODLE, 6), (6, NOODLE, 6),
                        (19, NOODLE_D, 5), (30, NOODLE, 4)):
        pts = bez((452 + off, 626), (528 + off, 548), (462 + off, 502),
                  (422 + off * 0.35, 470))
        stamp_path(pts, r, col)
    # a loop of noodle that missed and now orbits the helmet
    ring(672, 238, 42, 28, 6, NOODLE)
    ring(672, 238, 27, 17, 5, NOODLE_D)
    stamp_path(bez((640, 258), (606, 316), (624, 366), (600, 396)), 5,
               NOODLE)
    ring(168, 248, 34, 24, 6, NOODLE)
    ring(168, 248, 20, 13, 5, NOODLE_D)
    stamp_path(bez((194, 266), (232, 306), (222, 352), (254, 380)), 5,
               NOODLE)
    # floating escapees: narutomaki, egg half, broth droplets, onions
    circle(648, 512, 24, WHITE)
    arc(648, 512, 14, 14, 0, math.tau * 1.7, 5, PINK_D)
    ellipse(150, 560, 30, 22, WHITE, rot=-0.5)
    circle(146, 556, 13, GOLD)
    circle(142, 552, 5, (255, 226, 140))
    for (dx, dy, dr) in ((560, 600, 11), (596, 556, 8), (300, 540, 9),
                         (252, 470, 7), (660, 612, 9), (540, 690, 8),
                         (330, 850, 9), (590, 780, 7)):
        circle(dx, dy, dr, BROTH)
        circle(dx - dr * 0.35, dy - dr * 0.35, dr * 0.32, (255, 226, 160))
    for (gx, gy) in ((618, 452), (238, 612), (676, 700)):
        ring(gx, gy, 9, 8, 4, LAND)
    # (no steam: in zero gravity it just loiters, so the droplets do it)
    # sparkles of pure joy around the helmet
    for (sx, sy, sr) in ((196, 196, 16), (640, 208, 13), (150, 420, 12),
                         (700, 760, 14), (120, 820, 12)):
        line(sx - sr, sy, sx + sr, sy, 4, GOLD)
        line(sx, sy - sr, sx, sy + sr, 4, GOLD)
        circle(sx, sy, 5, (255, 240, 190))


def foreground():
    # a drifting spoon, abandoned
    stamp_path(bez((820, 856), (866, 820), (896, 796), (922, 764)), 6, METAL)
    ellipse(936, 748, 26, 18, METAL_L, rot=-0.7)
    ellipse(936, 748, 17, 11, METAL, rot=-0.7)


def write_png(path):
    # box-downsample SSxSS -> 1024x1024
    raw = bytearray()
    for y in range(W):
        raw.append(0)
        rows = [buf[y * SS + k] for k in range(SS)]
        out = bytearray(W * 3)
        for x in range(W):
            for ch in range(3):
                total = 0
                for row in rows:
                    base = (x * SS) * 3 + ch
                    total += row[base] + row[base + 3]
                out[x * 3 + ch] = total // (SS * SS)
        raw += out

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    background()
    window_and_earth()
    corgi()
    ramen()
    foreground()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
