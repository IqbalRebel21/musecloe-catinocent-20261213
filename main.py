#!/usr/bin/env python3
"""One Image: The Cat Is Innocent.

A flat, bold, single-frame picture drawn procedurally with the Python
standard library only (no Pillow in the grader sandbox): a perfectly
composed orange cat sits primly for the camera while a trail of huge
cobalt pawprints leads from a tipped paint can straight to its one
bright-blue front paw. One clue, no caption, readable at thumbnail size.

The scene is rasterised at 2x and box-downsampled to 1024x1024 for
smooth edges, then encoded as a PNG with zlib. Deterministic: both
grader runs write byte-identical output.
"""

import math
import os
import struct
import zlib

SIZE = 1024
SS = 2  # supersampling factor

# Palette: warm room, orange cat, one cobalt accent that carries the joke.
WALL = (247, 232, 201)
WALL_SHADE = (240, 219, 182)
BASEBOARD = (255, 250, 238)
FLOOR = (222, 164, 110)
FLOOR_LINE = (205, 146, 92)
RUG = (246, 227, 194)
RUG_RING = (224, 183, 138)
INK = (74, 46, 31)
CAT = (245, 154, 60)
CAT_DARK = (217, 122, 38)
CREAM = (255, 243, 224)
PINK = (242, 139, 168)
BLUSH = (250, 190, 170)
COBALT = (36, 86, 230)
COBALT_DARK = (24, 62, 176)
TEAL = (47, 140, 132)
GOLD = (250, 196, 64)
SILVER = (198, 206, 214)
SILVER_DARK = (148, 158, 170)
WHITE = (255, 255, 255)


class Canvas:
    """Tiny RGB rasteriser: ellipses, polygons, thick strokes, blobs."""

    def __init__(self, size=SIZE, ss=SS):
        self.size = size
        self.ss = ss
        self.w = size * ss
        self.px = bytearray(self.w * self.w * 3)

    def _set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.w:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def fill(self, color):
        self.px[:] = bytes(color) * (self.w * self.w)

    def rect(self, x, y, w, h, color):
        s = self.ss
        x0, y0 = int(x * s), int(y * s)
        x1, y1 = int((x + w) * s), int((y + h) * s)
        row = bytes(color) * max(0, x1 - x0)
        for yy in range(max(0, y0), min(self.w, y1)):
            i = (yy * self.w + max(0, x0)) * 3
            self.px[i:i + len(row)] = row

    def ellipse(self, cx, cy, rx, ry, color, rot=0.0, outline=None, ow=7):
        if outline is not None:
            self.ellipse(cx, cy, rx + ow / 2, ry + ow / 2, outline, rot)
        # Scanline fill: per row, solve the rotated-ellipse quadratic
        # for the x interval instead of testing every pixel.
        s = self.ss
        rad = math.radians(rot)
        cosr, sinr = math.cos(rad), math.sin(rad)
        reach = max(rx, ry) + 2
        y0 = int((cy - reach) * s)
        y1 = int((cy + reach) * s)
        a_coef = (cosr / rx) ** 2 + (sinr / ry) ** 2
        row_bytes = bytes(color)
        for yy in range(max(0, y0), min(self.w, y1)):
            dy = (yy + 0.5) / s - cy
            b_coef = 2 * dy * cosr * sinr * (1 / rx ** 2 - 1 / ry ** 2)
            c_coef = (dy * sinr / rx) ** 2 + (dy * cosr / ry) ** 2 - 1
            disc = b_coef * b_coef - 4 * a_coef * c_coef
            if disc < 0:
                continue
            root = math.sqrt(disc)
            xa = int((cx + (-b_coef - root) / (2 * a_coef)) * s)
            xb = int((cx + (-b_coef + root) / (2 * a_coef)) * s)
            xa, xb = max(0, xa), min(self.w, xb)
            if xb > xa:
                i = (yy * self.w + xa) * 3
                self.px[i:i + (xb - xa) * 3] = row_bytes * (xb - xa)

    def polygon(self, points, color, outline=None, ow=7):
        s = self.ss
        ys = [p[1] for p in points]
        y0, y1 = int(min(ys) * s), int(max(ys) * s)
        n = len(points)
        for yy in range(max(0, y0), min(self.w, y1)):
            y = (yy + 0.5) / s
            nodes = []
            for i in range(n):
                x_a, y_a = points[i]
                x_b, y_b = points[(i + 1) % n]
                if (y_a <= y < y_b) or (y_b <= y < y_a):
                    nodes.append(x_a + (y - y_a) / (y_b - y_a) * (x_b - x_a))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                xa = int(nodes[i] * s)
                xb = int(nodes[i + 1] * s)
                row = bytes(color) * max(0, xb - xa)
                j = (yy * self.w + max(0, xa)) * 3
                self.px[j:j + len(row)] = row
        if outline is not None:
            self.stroke(points + [points[0]], ow, outline)

    def stroke(self, points, width, color):
        """Thick polyline: stamp filled circles along each segment."""
        r = width / 2
        for i in range(len(points) - 1):
            x_a, y_a = points[i]
            x_b, y_b = points[i + 1]
            dist = math.hypot(x_b - x_a, y_b - y_a)
            steps = max(1, int(dist / max(1.0, r * 0.5)))
            for k in range(steps + 1):
                t = k / steps
                self.ellipse(x_a + (x_b - x_a) * t,
                             y_a + (y_b - y_a) * t, r, r, color)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color):
        steps = max(8, int(abs(a1 - a0) / 4))
        pts = []
        for k in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * k / steps)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.stroke(pts, width, color)

    def rrect(self, x, y, w, h, r, color, outline=None, ow=7):
        if outline is not None:
            self.rrect(x - ow / 2, y - ow / 2, w + ow, h + ow,
                       r + ow / 2, outline)
        self.rect(x + r, y, w - 2 * r, h, color)
        self.rect(x, y + r, w, h - 2 * r, color)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.ellipse(cx, cy, r, r, color)

    def blob(self, cx, cy, r, color, wobble):
        # Smooth organic puddle: radius modulated by layered sines.
        pts = []
        for k in range(72):
            a = 2 * math.pi * k / 72
            rr = r * (1 + wobble[0] * math.sin(3 * a + wobble[1])
                      + wobble[2] * math.sin(5 * a + wobble[3]))
            pts.append((cx + rr * math.cos(a), cy + rr * 0.60 * math.sin(a)))
        self.polygon(pts, color)

    def pawprint(self, cx, cy, size, angle, color):
        """One big print; toes point along `angle` degrees."""
        rad = math.radians(angle)
        fx, fy = math.cos(rad), math.sin(rad)      # forward
        sx, sy = -fy, fx                            # sideways
        # Pad and toes separated by gaps, like a real print icon:
        # merged shapes read as a blob, gaps read as a paw at thumbnail.
        # `size` is roughly the print's total width.
        self.ellipse(cx, cy, size * 0.30, size * 0.25, color, rot=angle)
        for off, fwd, tr in ((-0.37, 0.28, 0.115), (-0.125, 0.44, 0.125),
                             (0.125, 0.44, 0.125), (0.37, 0.28, 0.115)):
            tx = cx + fx * size * fwd + sx * size * off
            ty = cy + fy * size * fwd + sy * size * off
            self.ellipse(tx, ty, size * tr, size * tr * 1.25, color,
                         rot=angle)

    def downsample(self):
        """Box-average the supersampled buffer to SIZE x SIZE RGB rows."""
        s, w = self.ss, self.w
        out = bytearray(self.size * self.size * 3)
        for y in range(self.size):
            for x in range(self.size):
                r = g = b = 0
                for dy in range(s):
                    base = ((y * s + dy) * w + x * s) * 3
                    for dx in range(s):
                        i = base + dx * 3
                        r += self.px[i]
                        g += self.px[i + 1]
                        b += self.px[i + 2]
                j = (y * self.size + x) * 3
                n = s * s
                out[j], out[j + 1], out[j + 2] = r // n, g // n, b // n
        return bytes(out)


def draw_room(c):
    c.fill(WALL)
    # Quiet window top-right so the wall is a home, not a void.
    c.rrect(668, 84, 272, 308, 14, (214, 232, 238), outline=INK, ow=7)
    c.ellipse(742, 152, 34, 34, (250, 224, 150))
    c.polygon([(668, 392), (940, 392), (762, 300), (668, 330)],
              (190, 216, 200))
    c.rect(796, 84, 16, 308, BASEBOARD)
    c.rect(668, 228, 272, 16, BASEBOARD)
    c.rrect(648, 388, 312, 22, 10, BASEBOARD, outline=INK, ow=6)
    c.rect(0, 690, SIZE, SIZE - 690, FLOOR)
    for x in range(-200, SIZE, 256):  # floorboards, quiet diagonals
        c.stroke([(x, SIZE), (x + 130, 690)], 5, FLOOR_LINE)
    c.rect(0, 664, SIZE, 30, BASEBOARD)
    c.rect(0, 664, SIZE, 6, WALL_SHADE)
    # Rug the evidence crosses.
    c.ellipse(470, 892, 468, 128, RUG)
    c.arc(470, 892, 430, 104, 0, 360, 7, RUG_RING)
    c.arc(470, 892, 372, 80, 0, 360, 5, RUG_RING)


def draw_evidence(c):
    """Tipped paint can, cobalt puddle, and the trail to the cat."""
    # Puddle and a drip streak running back to the can's mouth.
    c.polygon([(700, 800), (742, 812), (716, 866), (676, 852)], COBALT)
    c.blob(692, 860, 102, COBALT, [0.10, 0.7, 0.05, 2.1])
    c.blob(598, 894, 50, COBALT, [0.12, 2.4, 0.05, 0.3])
    c.ellipse(662, 842, 44, 13, (96, 140, 245), rot=-12)

    # Paint can lying on its side, mouth open toward the puddle.
    body = [(742, 668), (918, 636), (946, 792), (770, 824)]
    c.polygon(body, SILVER, outline=INK, ow=8)
    label = [(792, 660), (866, 647), (886, 804), (812, 817)]
    c.polygon(label, COBALT)
    c.pawprint(842, 734, 48, -90, WHITE)
    c.ellipse(756, 746, 40, 80, SILVER_DARK, rot=12, outline=INK, ow=8)
    c.ellipse(752, 746, 27, 64, COBALT, rot=12)
    c.ellipse(748, 730, 12, 30, COBALT_DARK, rot=12)
    # Wire handle flopped over the top.
    c.arc(848, 700, 86, 92, 180, 335, 7, SILVER_DARK)
    # One drip escaping down the can's side.
    c.stroke([(770, 812), (762, 848)], 13, COBALT)
    c.ellipse(761, 856, 11, 14, COBALT)


def draw_cat(c):
    """Prim, front-facing, wide-eyed innocence. One paw is cobalt."""
    cx = 322
    # Tail curled neatly around the right side, striped.
    tail = [(490, 828), (556, 862), (572, 902), (508, 928), (444, 922)]
    c.stroke(tail, 66, INK)
    c.stroke(tail, 52, CAT)
    for x, y, a in ((552, 876, 40), (558, 906, 85), (508, 926, 130)):
        dx, dy = 20 * math.cos(math.radians(a)), 20 * math.sin(math.radians(a))
        c.stroke([(x - dx, y - dy), (x + dx, y + dy)], 13, CAT_DARK)

    # Haunches and hind paws.
    c.ellipse(cx - 150, 806, 96, 132, CAT, rot=14, outline=INK, ow=8)
    c.ellipse(cx + 150, 806, 96, 132, CAT, rot=-14, outline=INK, ow=8)
    c.ellipse(cx - 162, 922, 80, 35, CREAM, outline=INK, ow=8)
    c.ellipse(cx + 162, 922, 80, 35, CREAM, outline=INK, ow=8)
    for sx in (-1, 1):
        for off in (-28, 0, 28):
            c.stroke([(cx + sx * 162 + off, 902),
                      (cx + sx * 162 + off, 920)], 6, INK)

    # Body and cream belly.
    c.ellipse(cx, 648, 202, 252, CAT, outline=INK, ow=8)
    c.ellipse(cx, 706, 118, 168, CREAM)
    for sx in (-1, 1):  # flank stripes
        for i, y in enumerate((600, 656, 712)):
            c.stroke([(cx + sx * 196, y), (cx + sx * (150 - i * 6), y + 16)],
                     14, CAT_DARK)

    # Front legs side by side, paws together like a good cat.
    c.rrect(cx - 62, 688, 54, 196, 26, CAT, outline=INK, ow=8)
    c.rrect(cx + 8, 688, 54, 196, 26, CAT, outline=INK, ow=8)
    c.ellipse(cx - 35, 896, 50, 36, CREAM, outline=INK, ow=8)
    for off in (-18, 0, 18):
        c.stroke([(cx - 35 + off, 874), (cx - 35 + off, 894)], 6, INK)
    # THE paw: dipped to the wrist in cobalt, placed innocently in front.
    c.ellipse(cx + 35, 896, 52, 38, COBALT, outline=INK, ow=8)
    for off in (-19, 0, 19):
        c.stroke([(cx + 35 + off, 872), (cx + 35 + off, 894)], 6, COBALT_DARK)
    c.ellipse(cx + 18, 884, 13, 8, WHITE, rot=-18)

    # Ears.
    c.polygon([(cx - 148, 268), (cx - 118, 92), (cx - 8, 196)], CAT,
              outline=INK, ow=8)
    c.polygon([(cx + 148, 268), (cx + 118, 92), (cx + 8, 196)], CAT,
              outline=INK, ow=8)
    c.polygon([(cx - 122, 238), (cx - 106, 140), (cx - 44, 202)], PINK)
    c.polygon([(cx + 122, 238), (cx + 106, 140), (cx + 44, 202)], PINK)

    # Head.
    c.ellipse(cx, 348, 182, 172, CAT, outline=INK, ow=8)
    for off in (-52, 0, 52):  # forehead stripes
        c.stroke([(cx + off, 192), (cx + off, 238)], 15, CAT_DARK)
    for sx in (-1, 1):  # cheek stripes
        c.stroke([(cx + sx * 176, 392), (cx + sx * 132, 404)], 13, CAT_DARK)
        c.stroke([(cx + sx * 168, 438), (cx + sx * 128, 442)], 13, CAT_DARK)

    # Wide innocent eyes, brows raised, gaze straight at the viewer.
    for sx in (-1, 1):
        ex = cx + sx * 72
        c.arc(ex, 288, 46, 30, 195, 345, 9, INK)
        c.ellipse(ex, 352, 44, 54, WHITE, outline=INK, ow=7)
        c.ellipse(ex, 356, 21, 27, INK)
        c.ellipse(ex - 8, 342, 8, 10, WHITE)

    # Muzzle, nose, tiny prim mouth, whiskers, blush.
    c.ellipse(cx, 452, 98, 64, CREAM)
    c.ellipse(cx - 122, 448, 36, 19, BLUSH, rot=-8)
    c.ellipse(cx + 122, 448, 36, 19, BLUSH, rot=8)
    c.polygon([(cx - 19, 424), (cx + 19, 424), (cx, 448)], PINK,
              outline=INK, ow=5)
    c.arc(cx - 21, 448, 21, 17, 15, 165, 7, INK)
    c.arc(cx + 21, 448, 21, 17, 15, 165, 7, INK)
    for sx in (-1, 1):
        for dy, tilt in ((-16, -14), (2, 0), (20, 14)):
            c.stroke([(cx + sx * 74, 448 + dy),
                      (cx + sx * 196, 448 + dy + tilt)], 5, INK)

    # Collar with a bell: a respectable cat, clearly.
    c.arc(cx, 486, 128, 66, 18, 162, 26, TEAL)
    c.ellipse(cx, 556, 24, 24, GOLD, outline=INK, ow=6)
    c.stroke([(cx - 15, 562), (cx + 15, 562)], 6, INK)
    c.ellipse(cx, 572, 6, 6, INK)

    # The blue paw again, on top of everything, impossible to miss.
    c.ellipse(cx + 38, 902, 58, 42, COBALT, outline=INK, ow=8)
    for off in (-21, 0, 21):
        c.stroke([(cx + 38 + off, 876), (cx + 38 + off, 900)], 7, COBALT_DARK)
    c.ellipse(cx + 18, 890, 14, 9, WHITE, rot=-18)


def draw_trail(c):
    """Foreground prints, drawn last so nothing hides the evidence.

    They walk from the puddle across the rug toward the cat's blue
    paw, toes pointing the way the cat came.
    """
    c.pawprint(702, 948, 88, 212, COBALT)
    c.pawprint(606, 976, 92, 201, COBALT)
    c.pawprint(512, 980, 86, 193, COBALT)


def encode_png(rgb, size=SIZE):
    """Encode raw RGB rows as a PNG using only zlib/struct."""
    raw = bytearray()
    stride = size * 3
    for y in range(size):
        raw.append(0)  # filter: none
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def render():
    c = Canvas()
    draw_room(c)
    draw_evidence(c)
    draw_cat(c)
    draw_trail(c)
    return encode_png(c.downsample())


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    png = render()
    assert len(png) <= 1048576, f"entry.png is {len(png)} bytes, over 1 MiB"
    dest = os.path.join(out_dir, "entry.png")
    with open(dest, "wb") as fh:
        fh.write(png)
    print(f"wrote {dest}: {SIZE}x{SIZE} PNG, {len(png)} bytes")


if __name__ == "__main__":
    main()
