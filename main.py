#!/usr/bin/env python3
"""Deny Everything: an original editorial cartoon drawn in pure Python.

A golden retriever sits proudly in the exploded remains of a sofa
cushion, one paw raised as if swearing an oath, fluff everywhere,
captioned "I SAW NOTHING."  Standard library only: shapes are
rasterised on a 2x supersampled canvas and encoded as a 1024x1024 PNG.
"""

import math
import os
import struct
import zlib

SS = 2                      # supersampling factor for anti-aliasing
W = 1024 * SS
OUT = 1024

INK = (59, 42, 32)
WALL = (247, 232, 201)
WALL_SHADE = (238, 214, 170)
FLOOR = (201, 141, 95)
FLOOR_DARK = (176, 118, 74)
RUG = (178, 62, 58)
RUG_RING = (222, 158, 110)
SOFA = (31, 122, 120)
SOFA_LIGHT = (42, 157, 143)
SOFA_DARK = (20, 82, 79)
CUSHION = (46, 168, 152)
GOLD = (232, 168, 76)
GOLD_DARK = (199, 128, 47)
GOLD_LIGHT = (246, 199, 120)
CREAM = (252, 240, 214)
FLUFF = (255, 253, 247)
FLUFF_SHADE = (214, 226, 232)
RED = (205, 62, 52)
WHITE = (255, 255, 255)

canvas = bytearray(W * W * 3)


def _span(y, x0, x1, color):
    if y < 0 or y >= W:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    start = (y * W + x0) * 3
    canvas[start:start + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, color):
    for y in range(int(y0 * SS), int(y1 * SS) + 1):
        _span(y, x0 * SS, x1 * SS, color)


def ellipse(cx, cy, rx, ry, color):
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        t = (yy / SS - cy) / ry
        if abs(t) > 1:
            continue
        half = rx * math.sqrt(1 - t * t)
        _span(yy, (cx - half) * SS, (cx + half) * SS, color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def poly(points, color):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(pts)):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % len(pts)]
            if (y0 <= yy < y1) or (y1 <= yy < y0):
                nodes.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            _span(yy, nodes[i], nodes[i + 1], color)


def bezier(p0, p1, p2, p3, steps=28):
    out = []
    for i in range(steps + 1):
        t = i / steps
        u = 1 - t
        out.append((
            u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
            u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1],
        ))
    return out


def shape(segments, color):
    """Fill a closed shape made of cubic segments [(p1,p2,p3), ...]."""
    pts = []
    start = segments[0][0]
    for seg in segments:
        pts.extend(bezier(seg[0], seg[1], seg[2], seg[3])[:-1])
    poly(pts, color)
    return pts


def line(points, width, color):
    r = width / 2
    for i in range(len(points) - 1):
        (x0, y0), (x1, y1) = points[i], points[i + 1]
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) / 3))
        for s in range(steps + 1):
            t = s / steps
            circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, color)


def outline_ellipse(cx, cy, rx, ry, width, color=INK):
    pts = [(cx + rx * math.cos(a), cy + ry * math.sin(a))
           for a in [i * math.pi / 60 for i in range(121)]]
    line(pts, width, color)


def rounded_rect(x0, y0, x1, y1, r, color):
    rect(x0 + r, y0, x1 - r, y1, color)
    rect(x0, y0 + r, x1, y1 - r, color)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, color)


def puff(cx, cy, r):
    """One cloud of cushion stuffing: shaded base, white top, ink hint."""
    for dx, dy, rr in ((-0.55, 0.25, 0.62), (0.55, 0.28, 0.6), (0, 0.45, 0.7)):
        circle(cx + dx * r, cy + dy * r + 4, rr * r, FLUFF_SHADE)
    for dx, dy, rr in ((-0.6, 0.1, 0.62), (0.6, 0.12, 0.6), (0, -0.25, 0.78), (0, 0.3, 0.72)):
        circle(cx + dx * r, cy + dy * r, rr * r, FLUFF)


FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    " ": ["00000"] * 7,
}


def text(cx, cy, s, scale, color):
    width = len(s) * 6 * scale - scale
    x = cx - width / 2
    for ch in s:
        glyph = FONT[ch]
        for row, bits in enumerate(glyph):
            for col, bit in enumerate(bits):
                if bit == "1":
                    rect(x + col * scale, cy + row * scale,
                         x + (col + 1) * scale - 1, cy + (row + 1) * scale - 1, color)
        x += 6 * scale


def room():
    rect(0, 0, 1024, 770, WALL)
    for x in range(0, 1024, 128):                       # wallpaper stripes
        rect(x, 0, x + 34, 770, WALL_SHADE)
    rect(0, 752, 1024, 1024, FLOOR)
    for y in (812, 884, 956):                           # floorboards
        rect(0, y, 1024, y + 5, FLOOR_DARK)
    ellipse(512, 872, 430, 96, RUG)
    ellipse(512, 872, 386, 80, RUG_RING)
    ellipse(512, 872, 340, 66, RUG)
    # crooked picture frame, knocked askew by the blast
    poly([(96, 128), (300, 96), (322, 268), (118, 300)], INK)
    poly([(112, 140), (290, 112), (308, 254), (130, 284)], CREAM)
    circle(212, 182, 34, GOLD)                          # portrait of the suspect
    ellipse(212, 228, 52, 34, GOLD)
    circle(200, 174, 5, INK)
    circle(226, 174, 5, INK)
    ellipse(212, 196, 15, 10, CREAM)
    circle(212, 191, 6, INK)
    # a halo ring above the portrait, for irony
    outline_ellipse(212, 128, 40, 11, 6, (222, 170, 60))


def sofa():
    # backrest
    rounded_rect(128, 408, 896, 700, 70, INK)
    rounded_rect(140, 420, 884, 692, 62, SOFA)
    for x in (300, 512, 724):                           # backrest seams
        line([(x, 448), (x, 640)], 6, SOFA_DARK)
    # arms
    for x0 in (84, 786):
        rounded_rect(x0, 528, x0 + 154, 812, 58, INK)
        rounded_rect(x0 + 12, 540, x0 + 142, 800, 50, SOFA_LIGHT)
        ellipse(x0 + 77, 566, 52, 26, CUSHION)
    # seat base
    rounded_rect(196, 676, 828, 824, 36, INK)
    rounded_rect(208, 688, 816, 812, 30, SOFA_DARK)
    # the one surviving cushion, left
    rounded_rect(222, 626, 486, 736, 34, INK)
    rounded_rect(234, 638, 474, 724, 28, CUSHION)
    line([(254, 664), (454, 664)], 5, SOFA_DARK)
    # the exploded cushion, right: torn shell with a jagged mouth
    poly([(528, 640), (800, 632), (812, 730), (540, 742)], INK)
    poly([(540, 652), (788, 644), (798, 718), (552, 728)], SOFA_DARK)
    jag = [(566, 668), (610, 640), (648, 676), (692, 638), (728, 674),
           (764, 646), (786, 690), (742, 706), (700, 684), (656, 712),
           (612, 686), (576, 706)]
    poly(jag, (12, 46, 44))
    # torn flap hanging off the front
    shape([((640, 724), (700, 780), (668, 838), (596, 812)),
           ((596, 812), (566, 772), (600, 736), (640, 724))], CUSHION)
    line([(640, 724), (606, 786), (596, 812)], 6, INK)
    # little wooden legs
    for x in (170, 820):
        poly([(x, 812), (x + 34, 812), (x + 26, 862), (x + 8, 862)], INK)


def burst_fluff():
    """Stuffing erupting behind and around the dog."""
    for cx, cy, r in ((300, 560, 62), (392, 486, 70), (512, 452, 78),
                      (640, 486, 72), (732, 562, 64), (252, 650, 54),
                      (782, 652, 56), (448, 540, 66), (584, 540, 66)):
        puff(cx, cy, r)
    # airborne puffs with motion ticks
    for cx, cy, r in ((168, 372, 34), (856, 356, 38), (742, 238, 30),
                      (272, 252, 28), (896, 486, 30), (128, 500, 28)):
        puff(cx, cy, r)
    for (x0, y0, x1, y1) in ((196, 420, 232, 452), (828, 404, 796, 440),
                             (714, 282, 692, 318), (300, 296, 322, 330)):
        line([(x0, y0), (x1, y1)], 7, INK)


def wreckage():
    """The two torn halves of the cushion, splayed either side of the dog."""
    # left half, peeled open like a banana skin
    poly([(216, 724), (238, 612), (300, 660), (330, 596), (386, 668),
          (420, 624), (428, 736), (320, 762), (232, 752)], INK)
    poly([(232, 716), (250, 634), (300, 680), (330, 622), (380, 684),
          (408, 648), (412, 722), (322, 744), (246, 738)], CUSHION)
    poly([(262, 700), (300, 664), (330, 696), (368, 668), (392, 706),
          (330, 726), (278, 722)], (12, 46, 44))
    # right half, same treatment, mirrored
    poly([(808, 724), (786, 612), (724, 660), (694, 596), (638, 668),
          (604, 624), (596, 736), (704, 762), (792, 752)], INK)
    poly([(792, 716), (774, 634), (724, 680), (694, 622), (644, 684),
          (616, 648), (612, 722), (702, 744), (778, 738)], CUSHION)
    poly([(762, 700), (724, 664), (694, 696), (656, 668), (632, 706),
          (694, 726), (746, 722)], (12, 46, 44))
    # a sofa spring has escaped and is still bouncing
    spring = [(742 + 26 * math.cos(t), 560 - t * 16) for t in
              [i * 0.55 for i in range(16)]]
    line(spring, 9, INK)
    line(spring, 5, (150, 160, 170))
    # scraps of teal fabric caught in the fluff
    for pts in ([(286, 792), (340, 776), (322, 816)],
                [(700, 800), (752, 784), (736, 824)],
                [(470, 828), (516, 812), (502, 848)]):
        poly(pts, SOFA)
        line([pts[0], pts[1]], 5, INK)


def dog():
    # tail thumping proudly off to the right
    line(bezier((648, 742), (770, 760), (824, 700), (806, 628)), 54, INK)
    line(bezier((648, 742), (770, 760), (824, 700), (806, 628)), 40, GOLD)
    line(bezier((806, 628), (800, 596), (776, 578), (748, 582)), 34, GOLD_LIGHT)
    # haunches and hind paws planted in the wreckage
    ellipse(392, 726, 104, 92, INK)
    ellipse(392, 720, 94, 84, GOLD)
    ellipse(636, 726, 104, 92, INK)
    ellipse(636, 720, 94, 84, GOLD)
    for cx in (330, 698):
        ellipse(cx, 800, 74, 34, INK)
        ellipse(cx, 794, 66, 28, GOLD_LIGHT)
        for dx in (-26, 0, 26):
            line([(cx + dx, 778), (cx + dx, 798)], 6, INK)
    # upright, chest-out body
    shape([((408, 520), (400, 680), (420, 790), (512, 806)),
           ((512, 806), (604, 790), (624, 680), (616, 520)),
           ((616, 520), (570, 462), (454, 462), (408, 520))], INK)
    shape([((420, 528), (414, 676), (432, 776), (512, 792)),
           ((512, 792), (592, 776), (610, 676), (604, 528)),
           ((604, 528), (564, 476), (460, 476), (420, 528))], GOLD)
    shape([((466, 540), (458, 660), (478, 760), (512, 772)),
           ((512, 772), (546, 760), (566, 660), (558, 540)),
           ((558, 540), (536, 508), (488, 508), (466, 540))], CREAM)
    # left front leg straight down, paw on a drift of fluff
    line([(452, 620), (444, 772)], 62, INK)
    line([(452, 620), (444, 772)], 48, GOLD)
    ellipse(444, 792, 48, 26, INK)
    ellipse(444, 787, 41, 21, GOLD_LIGHT)
    for dx in (-18, 6):
        line([(444 + dx, 774), (444 + dx, 792)], 6, INK)
    # right paw raised high, swearing innocence
    line(bezier((592, 586), (676, 540), (700, 452), (684, 372)), 62, INK)
    line(bezier((592, 586), (676, 540), (700, 452), (684, 372)), 48, GOLD)
    ellipse(682, 338, 46, 56, INK)
    ellipse(682, 338, 38, 48, GOLD_LIGHT)
    ellipse(682, 356, 20, 16, (196, 120, 110))           # paw pad
    for dx, dy in ((-24, -34), (0, -42), (24, -34)):
        circle(682 + dx, 338 + dy, 11, (196, 120, 110))
    # long floppy ears
    shape([((404, 300), (330, 330), (322, 500), (386, 548)),
           ((386, 548), (428, 520), (430, 400), (404, 300))], INK)
    shape([((410, 318), (352, 346), (346, 486), (390, 528)),
           ((390, 528), (416, 498), (418, 402), (410, 318))], GOLD_DARK)
    shape([((620, 300), (694, 330), (702, 500), (638, 548)),
           ((638, 548), (596, 520), (594, 400), (620, 300))], INK)
    shape([((614, 318), (672, 346), (678, 486), (634, 528)),
           ((634, 528), (608, 498), (606, 402), (614, 318))], GOLD_DARK)
    # head held high
    ellipse(512, 392, 148, 138, INK)
    ellipse(512, 388, 138, 129, GOLD)
    ellipse(512, 322, 96, 62, GOLD_LIGHT)               # forehead sheen
    # muzzle
    ellipse(512, 462, 82, 58, INK)
    ellipse(512, 458, 74, 51, CREAM)
    ellipse(512, 430, 34, 24, INK)                      # nose
    ellipse(500, 421, 11, 7, (120, 100, 92))
    line([(512, 452), (512, 474)], 7, INK)
    line([(478, 488), (546, 488)], 8, INK)              # flat, unbothered mouth
    # eyes sliding sideways, away from the evidence
    for cx in (452, 572):
        ellipse(cx, 378, 30, 34, WHITE)
        outline_ellipse(cx, 378, 30, 34, 6)
        circle(cx - 13, 384, 13, INK)
        circle(cx - 17, 378, 4, WHITE)
    # brows raised in wounded innocence
    line(bezier((416, 326), (446, 306), (478, 306), (492, 322)), 10, INK)
    line(bezier((532, 322), (546, 306), (578, 306), (608, 326)), 10, INK)
    # blush of pure conscience
    ellipse(408, 440, 26, 15, (240, 160, 130))
    ellipse(616, 440, 26, 15, (240, 160, 130))
    # a wig of fluff landed on his head; he has not noticed
    puff(512, 238, 58)
    puff(440, 262, 38)
    puff(588, 260, 40)
    puff(512, 206, 40)


def foreground():
    for cx, cy, r in ((238, 806, 46), (796, 812, 50), (512, 838, 44),
                      (150, 724, 34), (884, 720, 36), (660, 846, 34),
                      (356, 852, 32)):
        puff(cx, cy, r)
    # the cushion's red squeaky toy, untouched, obviously
    circle(884, 848, 30, INK)
    circle(884, 846, 25, RED)
    circle(874, 836, 8, (240, 150, 140))
    # caption banner
    rounded_rect(176, 896, 848, 990, 40, INK)
    rounded_rect(188, 908, 836, 978, 32, SOFA_DARK)
    text(512, 922, "I SAW NOTHING.", 7, CREAM)


def draw():
    room()
    sofa()
    burst_fluff()
    wreckage()
    dog()
    foreground()


def encode_png():
    raw = bytearray()
    for y in range(OUT):
        raw.append(0)
        for x in range(OUT):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * W + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += canvas[i]
                    g += canvas[i + 1]
                    b += canvas[i + 2]
            n = SS * SS
            raw += bytes((r // n, g // n, b // n))

    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    ihdr = struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def main():
    draw()
    png = encode_png()
    assert len(png) <= 1048576, f"entry.png over 1 MiB: {len(png)}"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as handle:
        handle.write(png)
    print(f"wrote entry.png (1024x1024, {len(png)} bytes)")


if __name__ == "__main__":
    main()
