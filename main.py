#!/usr/bin/env python3
"""Deny Everything: a golden retriever, an exploded sofa cushion, total calm.

Stdlib-only editorial cartoon renderer. Draws at 2x and box-downsamples
for clean anti-aliased edges, then writes a 1024x1024 PNG.
"""
import math
import os
import random
import struct
import zlib

SS = 2
W = H = 1024
BW = BH = W * SS
buf = bytearray(BW * BH * 3)

# palette
INK = (59, 42, 32)
WALL = (247, 231, 205)
WALL_D = (238, 214, 178)
FLOOR = (176, 116, 72)
FLOOR_D = (150, 94, 56)
RUG = (164, 62, 58)
RUG_D = (140, 48, 48)
SOFA = (43, 105, 100)
SOFA_L = (62, 133, 126)
SOFA_D = (31, 79, 76)
SOFA_XD = (22, 58, 56)
FABRIC_IN = (214, 190, 150)
FLUFF = (255, 253, 248)
FLUFF_SH = (216, 210, 198)
GOLD = (226, 164, 74)
GOLD_D = (196, 128, 48)
GOLD_XD = (168, 102, 36)
CREAM = (250, 226, 182)
NOSE = (43, 32, 28)
PINK = (232, 150, 140)
WHITE = (255, 255, 255)


def span(y, x0, x1, col):
    if y < 0 or y >= BH:
        return
    x0 = max(0, x0)
    x1 = min(BW - 1, x1)
    if x1 < x0:
        return
    i = (y * BW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def rect(x, y, w, h, col):
    x, y, w, h = int(x * SS), int(y * SS), int(w * SS), int(h * SS)
    for yy in range(y, y + h):
        span(yy, x, x + w - 1, col)


def ellipse(cx, cy, rx, ry, col):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(yy, int(cx - dx), int(cx + dx), col)


def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)


def poly(pts, col):
    pts = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, int(xs[i]), int(xs[i + 1]), col)


def rrect(x, y, w, h, r, col):
    rect(x + r, y, w - 2 * r, h, col)
    rect(x, y + r, w, h - 2 * r, col)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, col)


def thick_line(x1, y1, x2, y2, w, col):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist / max(1.0, w * 0.35)))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, col)


def poly_line(pts, w, col, close=False):
    seq = list(pts) + ([pts[0]] if close else [])
    for a, b in zip(seq, seq[1:]):
        thick_line(a[0], a[1], b[0], b[1], w, col)


def ellipse_outline(cx, cy, rx, ry, w, col, a0=0, a1=360):
    steps = max(24, int((a1 - a0) / 3))
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            thick_line(prev[0], prev[1], p[0], p[1], w, col)
        prev = p


def outlined_ellipse(cx, cy, rx, ry, col, w=5):
    ellipse(cx, cy, rx + w / 2, ry + w / 2, INK)
    ellipse(cx, cy, rx, ry, col)


def outlined_rrect(x, y, w, h, r, col, ow=5):
    rrect(x - ow / 2, y - ow / 2, w + ow, h + ow, r + ow / 2, INK)
    rrect(x, y, w, h, r, col)


def cloud(cx, cy, s, seed=0, puffs=9):
    """A mound of cushion stuffing: grey rim under overlapping white puffs."""
    rnd = random.Random(seed)
    blobs = []
    for i in range(puffs):
        t = i / max(1, puffs - 1)
        bx = cx + (t - 0.5) * 2.0 * s + rnd.uniform(-0.08, 0.08) * s
        by = cy - math.sin(t * math.pi) * 0.24 * s + rnd.uniform(-0.06, 0.06) * s
        br = s * (0.27 + 0.20 * math.sin(t * math.pi)) * rnd.uniform(0.85, 1.1)
        blobs.append((bx, by, br))
    for bx, by, br in blobs:
        circle(bx, by + br * 0.14, br, FLUFF_SH)
    for bx, by, br in blobs:
        circle(bx, by, br * 0.96, FLUFF)


def fluff_bit(cx, cy, r, seed=0):
    """One compact tuft of stuffing (not a cloud): three round puffs."""
    rnd = random.Random(seed)
    blobs = [(cx, cy, r * 0.62),
             (cx - r * 0.55, cy + r * 0.18, r * 0.45),
             (cx + r * 0.55, cy + r * 0.16, r * 0.48),
             (cx + rnd.uniform(-0.2, 0.2) * r, cy - r * 0.38, r * 0.42)]
    for bx, by, br in blobs:
        circle(bx, by + br * 0.16, br, FLUFF_SH)
    for bx, by, br in blobs:
        circle(bx, by, br * 0.95, FLUFF)


# ---------------------------------------------------------------- scene
def draw_room():
    rect(0, 0, W, 880, WALL)
    rect(0, 560, W, 320, FLOOR)
    for i in range(9):  # floor planks
        y = 585 + i * 36
        thick_line(0, y, W, y - 14, 3, FLOOR_D)
    for x in (120, 340, 560, 780, 950):  # wall panel seams
        thick_line(x, 30, x, 545, 3, WALL_D)
    rect(0, 545, W, 16, WALL_D)
    # crooked picture frame, fluff stuck to it: the blast reached here too
    frame = [(96, 96), (286, 74), (302, 238), (112, 262)]
    poly(frame, INK)
    poly([(112, 112), (272, 92), (286, 224), (126, 244)], (196, 222, 226))
    circle(215, 140, 26, (244, 205, 92))          # painted sun
    poly([(126, 244), (190, 168), (238, 244)], (110, 160, 120))
    poly([(200, 244), (252, 182), (286, 224), (286, 244)], (86, 138, 104))
    fluff_bit(292, 92, 30, seed=11)
    fluff_bit(104, 250, 24, seed=12)
    # second frame, also askew, other side
    frame2 = [(756, 120), (920, 142), (906, 282), (742, 258)]
    poly(frame2, INK)
    poly([(772, 136), (904, 154), (892, 264), (758, 244)], (246, 226, 196))
    ellipse(832, 196, 34, 44, GOLD)               # painted ancestor dog
    ellipse(832, 158, 30, 26, GOLD)
    ellipse(802, 168, 12, 30, GOLD_D)
    ellipse(862, 168, 12, 30, GOLD_D)
    circle(820, 154, 4, INK)
    circle(844, 154, 4, INK)
    ellipse(832, 170, 10, 7, NOSE)
    fluff_bit(748, 128, 26, seed=13)
    # rug
    ellipse(512, 812, 452, 74, INK)
    ellipse(512, 808, 446, 70, RUG)
    ellipse(512, 808, 392, 54, RUG_D)
    ellipse(512, 808, 340, 42, RUG)


def draw_sofa():
    # legs
    for x in (150, 836):
        poly([(x, 742), (x + 34, 742), (x + 28, 792), (x + 6, 792)], INK)
    # backrest
    outlined_rrect(128, 292, 768, 330, 58, SOFA, 6)
    # back cushions: left and right intact, centre one slumped behind the crater
    for x in (168, 660):
        outlined_rrect(x, 322, 196, 238, 40, SOFA_L, 5)
        circle(x + 98, 442, 10, SOFA_D)
        poly_line([(x + 26, 352), (x + 26, 530)], 4, SOFA)
        poly_line([(x + 170, 352), (x + 170, 530)], 4, SOFA)
    outlined_rrect(398, 330, 228, 220, 42, SOFA_L, 5)
    # arms
    outlined_rrect(88, 452, 128, 292, 52, SOFA, 6)
    outlined_rrect(808, 452, 128, 292, 52, SOFA, 6)
    ellipse(152, 500, 44, 34, SOFA_L)
    ellipse(872, 500, 44, 34, SOFA_L)
    # base front
    outlined_rrect(128, 640, 768, 112, 30, SOFA_D, 6)
    # intact seat cushions either side of the explosion
    outlined_rrect(196, 566, 196, 96, 30, SOFA_L, 5)
    outlined_rrect(632, 566, 196, 96, 30, SOFA_L, 5)
    poly_line([(222, 596), (366, 596)], 4, SOFA)
    poly_line([(658, 596), (802, 596)], 4, SOFA)
    # the exploded centre cushion: dark crater, torn flaps, burst seam
    ellipse(512, 622, 158, 66, INK)
    ellipse(512, 618, 150, 60, SOFA_XD)
    ellipse(512, 624, 118, 44, (16, 40, 38))
    flaps = [
        [(382, 596), (300, 540), (352, 640), (404, 648)],
        [(642, 596), (726, 536), (674, 642), (620, 648)],
        [(430, 664), (398, 724), (486, 700), (500, 664)],
        [(596, 664), (630, 726), (540, 702), (526, 664)],
    ]
    for f in flaps:
        poly([(x, y + 5) for x, y in f], INK)
        poly(f, FABRIC_IN)
    # burst stitching zig-zagging out of the crater
    zig = [(392, 600), (420, 578), (446, 602), (474, 576), (502, 600),
           (530, 576), (558, 602), (586, 578), (614, 600), (638, 584)]
    poly_line(zig, 6, WHITE)
    poly_line([(x, y + 52) for x, y in zig], 6, WHITE)


def draw_dog():
    cx = 512
    # tail sweeping out to the right, tip buried in fluff
    poly_line([(610, 668), (700, 690), (764, 656)], 46, INK)
    poly_line([(610, 668), (700, 690), (764, 656)], 36, GOLD)
    poly_line([(700, 690), (764, 656)], 30, CREAM)
    # haunches splayed either side, planted in the crater
    outlined_ellipse(cx - 128, 652, 84, 72, GOLD, 6)
    outlined_ellipse(cx + 128, 652, 84, 72, GOLD, 6)
    # body, chest out, sitting very upright and very proud
    poly([(cx - 118, 680), (cx - 96, 452), (cx - 40, 408), (cx + 40, 408),
          (cx + 96, 452), (cx + 118, 680)], INK)
    poly([(cx - 110, 672), (cx - 89, 456), (cx - 38, 416), (cx + 38, 416),
          (cx + 89, 456), (cx + 110, 672)], GOLD)
    ellipse(cx, 560, 66, 118, CREAM)              # cream chest bib
    # a proud little chest ruff where bib meets gold
    poly_line([(cx - 44, 452), (cx - 22, 478), (cx, 452), (cx + 22, 478),
               (cx + 44, 452)], 5, GOLD_D)
    # front legs straight down into the stuffing, paws planted
    for dx in (-58, 58):
        outlined_rrect(cx + dx - 30, 540, 60, 150, 26, GOLD, 6)
        outlined_ellipse(cx + dx, 694, 44, 26, GOLD, 6)
        for toe in (-18, 0, 18):
            thick_line(cx + dx + toe, 682, cx + dx + toe, 700, 5, GOLD_XD)
    # hind paws poking out of the fluff at the sides
    for dx, sgn in ((-196, -1), (196, 1)):
        outlined_ellipse(cx + dx, 706, 52, 28, GOLD, 6)
        for toe in (-20, 0, 20):
            thick_line(cx + dx + toe, 694, cx + dx + toe, 712, 5, GOLD_XD)
    # ears: long, floppy, darker gold, framing the face
    for sgn in (-1, 1):
        ex = cx + sgn * 128
        poly([(ex - sgn * 30, 206), (ex + sgn * 26, 214), (ex + sgn * 56, 272),
              (ex + sgn * 56, 392), (ex + sgn * 34, 456), (ex - sgn * 2, 480),
              (ex - sgn * 36, 440), (ex - sgn * 46, 340), (ex - sgn * 44, 258)], INK)
        poly([(ex - sgn * 26, 216), (ex + sgn * 22, 224), (ex + sgn * 48, 276),
              (ex + sgn * 48, 388), (ex + sgn * 28, 446), (ex - sgn * 2, 468),
              (ex - sgn * 30, 432), (ex - sgn * 38, 340), (ex - sgn * 36, 262)], GOLD_D)
        poly_line([(ex + sgn * 16, 280), (ex + sgn * 22, 400)], 6, GOLD_XD)
        poly_line([(ex - sgn * 8, 300), (ex - sgn * 4, 410)], 6, GOLD_XD)
    # head, chin up
    outlined_ellipse(cx, 300, 138, 126, GOLD, 7)
    ellipse(cx, 238, 96, 62, (238, 186, 104))     # forehead light
    # muzzle
    outlined_ellipse(cx, 378, 76, 56, CREAM, 6)
    ellipse(cx, 348, 34, 24, NOSE)
    ellipse(cx - 11, 340, 11, 7, (120, 104, 96))  # nose shine
    thick_line(cx, 370, cx, 392, 6, INK)
    # the mouth: one flat, unbothered line, ticked up at one corner
    poly_line([(cx - 40, 404), (cx + 34, 404), (cx + 48, 394)], 7, INK)
    circle(cx - 88, 386, 20, PINK)                # faint blush
    circle(cx + 88, 386, 20, PINK)
    ellipse(cx, 378, 76, 56, CREAM)
    ellipse(cx, 348, 34, 24, NOSE)
    ellipse(cx - 11, 340, 11, 7, (120, 104, 96))
    thick_line(cx, 370, cx, 392, 6, INK)
    poly_line([(cx - 40, 404), (cx + 34, 404), (cx + 48, 394)], 7, INK)
    # eyes: half-lidded, pupils slid hard to the side. Saw nothing.
    for dx in (-62, 62):
        outlined_ellipse(cx + dx, 300, 30, 26, WHITE, 5)
        circle(cx + dx - 15, 304, 13, INK)        # pupil looking away
        circle(cx + dx - 19, 299, 4, WHITE)
        # heavy calm eyelid
        poly([(cx + dx - 32, 300), (cx + dx - 30, 272), (cx + dx + 30, 272),
              (cx + dx + 32, 300), (cx + dx, 288)], GOLD)
        poly_line([(cx + dx - 32, 298), (cx + dx, 286), (cx + dx + 32, 298)], 6, INK)
    # raised innocent brows
    poly_line([(cx - 96, 248), (cx - 62, 234), (cx - 30, 246)], 8, GOLD_XD)
    poly_line([(cx + 30, 246), (cx + 62, 234), (cx + 96, 248)], 8, GOLD_XD)
    # evidence: a tuft of stuffing worn like a hat, one bit on the ear
    fluff_bit(cx + 44, 176, 44, seed=21)
    fluff_bit(cx - 150, 330, 30, seed=22)


def draw_fluff_back():
    """Stuffing erupting behind the dog, out of the burst cushion."""
    cloud(512, 612, 150, seed=31, puffs=11)
    cloud(336, 636, 96, seed=32, puffs=9)
    cloud(692, 636, 96, seed=33, puffs=9)
    fluff_bit(392, 540, 40, seed=45)
    fluff_bit(638, 536, 42, seed=46)


def draw_fluff_front():
    # the drift the dog is enthroned in: around the paws, never over the chest
    cloud(512, 776, 132, seed=51, puffs=11)
    cloud(316, 776, 96, seed=52, puffs=9)
    cloud(712, 776, 96, seed=53, puffs=9)
    # drifts on the floor, spilling toward the viewer
    cloud(196, 840, 92, seed=34, puffs=9)
    cloud(824, 842, 96, seed=35, puffs=9)
    cloud(512, 858, 116, seed=36, puffs=10)
    cloud(112, 764, 62, seed=37, puffs=7)
    cloud(916, 760, 64, seed=38, puffs=7)
    # on the sofa arms and intact cushions
    fluff_bit(152, 478, 48, seed=41)
    fluff_bit(872, 474, 50, seed=42)
    fluff_bit(262, 584, 40, seed=43)
    fluff_bit(762, 580, 42, seed=44)
    # airborne bits, still settling
    rnd = random.Random(99)
    for i in range(34):
        x = rnd.uniform(60, 964)
        y = rnd.uniform(60, 600)
        if 350 < x < 674 and 140 < y < 480:
            continue  # keep the face clear
        r = rnd.uniform(8, 18)
        fluff_bit(x, y, r, seed=100 + i)
    # a torn scrap of cushion cover pinned under one front paw
    poly([(404, 700), (468, 686), (478, 744), (430, 762), (402, 734)], INK)
    poly([(410, 704), (462, 692), (470, 740), (432, 754), (408, 732)], SOFA_L)
    poly_line([(416, 716), (464, 704)], 5, WHITE)
    fluff_bit(452, 706, 26, seed=47)


FONT = {
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'B': ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    'C': ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'F': ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    'H': ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    'I': ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    'U': ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    'V': ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    '.': ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ' ': ["00000"] * 7,
}


def draw_caption():
    rect(0, 880, W, 144, WHITE)
    thick_line(0, 882, W, 882, 5, INK)
    lines = ["I HAVE NEVER SEEN", "THIS CUSHION BEFORE."]
    scale = 6
    cw = 5 * scale + 8
    for li, line in enumerate(lines):
        tw = len(line) * cw - 8
        x0 = (W - tw) // 2
        y0 = 902 + li * 58
        for ci, ch in enumerate(line):
            glyph = FONT[ch]
            for gy, row in enumerate(glyph):
                for gx, bit in enumerate(row):
                    if bit == '1':
                        rect(x0 + ci * cw + gx * scale, y0 + gy * scale,
                             scale + 1, scale + 1, INK)


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * BW * 3
        r1 = (2 * y + 1) * BW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
    return out


def write_png(path, pixels):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw_room()
    draw_sofa()
    draw_fluff_back()
    draw_dog()
    draw_fluff_front()
    draw_caption()
    pixels = downsample()
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
        size = write_png(path, pixels)
    except OSError:
        path = "entry.png"
        size = write_png(path, pixels)
    print(f"wrote {path} {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
