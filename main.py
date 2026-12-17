"""World's Worst Alarm Clock: Wake the Cat.

One caption-free square picture, drawn with a pure-stdlib rasterizer
(the grader python has no third-party packages) at 2x supersampling,
box-downscaled to 1024x1024 PNG, written to /output/entry.png.
No text anywhere in the picture. Revision 2 (champion): everything
pulled inside the frame, the megaphone stops short of the cat's ear so
the paw plugging that ear reads clearly, bell-shake arcs hug the bells,
and a tipped water bucket on the floor shows one more failed attempt.
"""

import math
import os
import struct
import zlib

S = 2
W = 1024
INK = (38, 34, 64)
WHITE = (255, 255, 255)


class Canvas:
    def __init__(self, w, h, color):
        self.w, self.h = w, h
        self.buf = bytearray(bytes(color) * (w * h))

    def _row(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0)); x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        self.buf[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def ellipse(self, cx, cy, rx, ry, color):
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._row(y, cx - dx, cx + dx, color)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0 * S), int(y1 * S) + 1):
            self._row(y, x0 * S, x1 * S, color)

    def polygon(self, points, color):
        pts = [(x * S, y * S) for x, y in points]
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for i in range(len(pts)):
                x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._row(y, xs[i], xs[i + 1], color)

    def line(self, points, color, width=6):
        for i in range(len(points) - 1):
            x1, y1 = points[i]; x2, y2 = points[i + 1]
            steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * S))
            for k in range(steps + 1):
                t = k / steps
                self.ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                             width / 2, width / 2, color)

    def arc(self, cx, cy, rx, ry, start, end, color, width=6):
        steps = max(8, int(abs(end - start)))
        prev = None
        for k in range(steps + 1):
            a = math.radians(start + (end - start) * k / steps)
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.line([prev, p], color, width)
            prev = p

    def rrect(self, x0, y0, x1, y1, r, color):
        self.rect(x0 + r, y0, x1 - r, y1, color)
        self.rect(x0, y0 + r, x1, y1 - r, color)
        for cx, cy in [(x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)]:
            self.ellipse(cx, cy, r, r, color)

    def downscale_png(self):
        w, h = self.w // 2, self.h // 2
        src, sw = self.buf, self.w * 3
        raw = bytearray()
        for y in range(h):
            raw.append(0)
            r0, r1 = (2 * y) * sw, (2 * y + 1) * sw
            for x in range(w):
                i = x * 6
                for c in range(3):
                    raw.append((src[r0 + i + c] + src[r0 + i + 3 + c]
                                + src[r1 + i + c] + src[r1 + i + 3 + c] + 2) >> 2)

        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data
                    + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

        ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
                + chunk(b"IEND", b""))


def ell(d, cx, cy, rx, ry, fill, outline=None, width=6):
    if outline:
        d.ellipse(cx, cy, rx + width, ry + width, outline)
    d.ellipse(cx, cy, rx, ry, fill)


def circ(d, cx, cy, r, fill, outline=None, width=6):
    ell(d, cx, cy, r, r, fill, outline, width)


def poly(d, points, fill, outline=None, width=6):
    d.polygon(points, fill)
    if outline:
        d.line(points + [points[0]], outline, width)


def rrect(d, box, r, fill, outline=None, width=6):
    x0, y0, x1, y1 = box
    if outline:
        d.rrect(x0 - width, y0 - width, x1 + width, y1 + width, r + width, outline)
    d.rrect(x0, y0, x1, y1, r, fill)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# palette
NIGHT_TOP = (30, 34, 84)
NIGHT_BOT = (74, 62, 128)
MOON = (255, 236, 170)
BED = (96, 64, 140)
BLANKET = (64, 170, 190)
BLANKET_D = (42, 128, 150)
PILLOW = (250, 244, 230)
CAT = (246, 140, 44)
CAT_D = (214, 102, 26)
CAT_L = (255, 196, 120)
CREAM = (255, 240, 214)
PINK = (255, 150, 150)
RED = (232, 58, 58)
RED_D = (188, 36, 44)
GOLD = (255, 196, 48)
FACE = (255, 250, 236)
TEAL = (28, 178, 168)
SWEAT = (140, 215, 255)


def background(d):
    for i in range(64):
        y0 = i * W / 64
        d.rect(0, y0, W, y0 + W / 64 + 1, lerp(NIGHT_TOP, NIGHT_BOT, i / 63))
    # window with moon, top right
    rrect(d, [742, 56, 962, 286], 26, (22, 26, 70), INK, 7)
    circ(d, 888, 132, 44, MOON)
    circ(d, 866, 118, 40, (22, 26, 70))
    for x, y, r in [(792, 104, 6), (824, 196, 5), (920, 228, 6), (780, 240, 4)]:
        circ(d, x, y, r, WHITE)
    d.line([(852, 56), (852, 286)], INK, 8)
    # floor + rug under the clock
    d.rect(0, 884, W, W, (52, 40, 92))
    d.line([(0, 884), (W, 884)], INK, 7)
    ell(d, 212, 946, 196, 46, (112, 72, 150), INK, 6)
    ell(d, 212, 946, 140, 30, (140, 96, 178))


def bed_and_cat(d):
    # headboard + mattress + blanket
    rrect(d, [330, 470, 1010, 900], 40, BED, INK, 7)
    rrect(d, [318, 640, 1016, 892], 44, PILLOW, INK, 7)
    rrect(d, [470, 700, 1016, 892], 44, BLANKET, INK, 7)
    for x in range(540, 1000, 92):
        d.line([(x, 716), (x - 26, 876)], BLANKET_D, 10)
    # pillow under cat head
    ell(d, 700, 636, 238, 84, PILLOW, INK, 7)
    ell(d, 700, 622, 210, 66, WHITE)
    # body: huge loaf under blanket edge, belly rising
    ell(d, 742, 664, 252, 138, CAT, INK, 8)
    ell(d, 742, 690, 196, 104, CAT_L)
    # blanket pulled over lower body
    poly(d, [(486, 736), (1016, 700), (1016, 892), (486, 892)], BLANKET)
    d.line([(486, 736), (1016, 700)], INK, 8)
    for x in range(560, 1000, 92):
        d.line([(x, 730), (x - 24, 876)], BLANKET_D, 10)
    # tail draped over the blanket, tip twitching in its sleep
    d.line([(876, 724), (948, 756), (966, 828)], INK, 56)
    d.line([(876, 724), (948, 756), (966, 828)], CAT, 44)
    for x, y in [(918, 738), (954, 782)]:
        d.line([(x - 14, y - 16), (x + 14, y + 16)], CAT_D, 11)
    # head, big and blissful, resting left on pillow
    ell(d, 618, 540, 176, 146, CAT, INK, 8)
    # ears
    poly(d, [(492, 472), (470, 352), (586, 414)], CAT, INK, 8)
    poly(d, [(744, 472), (772, 352), (654, 414)], CAT, INK, 8)
    poly(d, [(500, 446), (492, 384), (552, 420)], PINK)
    poly(d, [(738, 446), (750, 384), (688, 420)], PINK)
    # forehead stripes
    for dx in (-56, 0, 56):
        d.line([(618 + dx, 402), (618 + dx, 446)], CAT_D, 14)
    # muzzle
    ell(d, 618, 606, 96, 62, CREAM)
    # closed happy eyes (downward arcs)
    d.arc(540, 536, 44, 34, 15, 165, INK, 11)
    d.arc(696, 536, 44, 34, 15, 165, INK, 11)
    # nose + contented mouth
    poly(d, [(596, 584), (640, 584), (618, 606)], (232, 96, 110), INK, 5)
    d.arc(584, 596, 36, 30, 10, 150, INK, 8)
    d.arc(652, 596, 36, 30, 30, 170, INK, 8)
    # whiskers drooping
    for sx, sy, ex, ey in [(520, 596, 420, 578), (524, 622, 428, 634),
                           (716, 596, 816, 578), (712, 622, 808, 634)]:
        d.line([(sx, sy), (ex, ey)], INK, 5)
    ell(d, 492, 590, 34, 20, PINK)
    ell(d, 744, 590, 34, 20, PINK)
    # one paw clamped over the ear nearest the clock: plugging it,
    # with a pink earplug peeking out for good measure
    circ(d, 512, 428, 17, PINK, INK, 5)
    ell(d, 478, 470, 62, 44, CAT, INK, 8)
    for dx in (-28, 0, 28):
        d.line([(478 + dx, 442), (478 + dx, 470)], CAT_D, 8)
    ell(d, 478, 486, 30, 16, CAT_L)
    # sleep bubbles rising
    for x, y, r in [(806, 420, 17), (852, 356, 25), (910, 282, 35)]:
        circ(d, x, y, r, (196, 226, 255), WHITE, 5)
        circ(d, x - r * 0.35, y - r * 0.35, r * 0.3, WHITE)


def clock(d):
    cx, cy, r = 216, 522, 148
    # short shake arcs hugging each bell
    for bx in (cx - 112, cx + 112):
        for rr in (84, 112):
            d.arc(bx, cy - 132, rr, rr * 0.8, 195, 345, GOLD, 10)
    # legs mid-jump, splayed
    d.line([(cx - 74, cy + 124), (cx - 118, cy + 352)], INK, 20)
    d.line([(cx + 74, cy + 124), (cx + 128, cy + 340)], INK, 20)
    ell(d, cx - 130, cy + 364, 46, 21, RED, INK, 6)
    ell(d, cx + 140, cy + 352, 46, 21, RED, INK, 6)
    # bells
    ell(d, cx - 118, cy - 138, 66, 48, GOLD, INK, 7)
    ell(d, cx + 118, cy - 138, 66, 48, GOLD, INK, 7)
    d.line([(cx - 60, cy - 118), (cx - 30, cy - 196)], INK, 14)
    d.line([(cx + 60, cy - 118), (cx + 30, cy - 196)], INK, 14)
    circ(d, cx, cy - 204, 24, RED, INK, 6)
    # body
    circ(d, cx, cy, r, RED, INK, 9)
    circ(d, cx, cy, r - 30, FACE, INK, 6)
    # hour ticks (no numerals: no text)
    for i in range(12):
        a = math.radians(i * 30)
        r1 = r - 52 if i % 3 == 0 else r - 44
        d.line([(cx + r1 * math.cos(a), cy + r1 * math.sin(a)),
                (cx + (r - 36) * math.cos(a), cy + (r - 36) * math.sin(a))],
               INK, 10 if i % 3 == 0 else 6)
    # hands at seven, straining
    d.line([(cx, cy), (cx - 44, cy + 66)], INK, 15)
    d.line([(cx, cy), (cx + 6, cy - 88)], RED_D, 11)
    circ(d, cx, cy, 15, INK)
    # panicked face on the dial: wide eyes above hands, shouting mouth
    circ(d, cx - 52, cy - 58, 25, WHITE, INK, 6)
    circ(d, cx + 52, cy - 58, 25, WHITE, INK, 6)
    circ(d, cx - 44, cy - 52, 10, INK)
    circ(d, cx + 60, cy - 52, 10, INK)
    ell(d, cx, cy + 76, 34, 42, (120, 30, 40), INK, 6)
    ell(d, cx, cy + 96, 20, 16, PINK)
    # sweat flying
    for x, y, rr in [(cx - 178, cy - 60, 15), (cx + 182, cy - 96, 17),
                     (cx - 196, cy + 40, 13)]:
        poly(d, [(x, y - rr * 1.7), (x - rr * 0.85, y + rr * 0.4),
                 (x + rr * 0.85, y + rr * 0.4)], SWEAT)
        circ(d, x, y + rr * 0.4, rr * 0.85, SWEAT)
    # arm with megaphone aimed at the cat's plugged ear, stopping short
    d.line([(cx + 128, cy + 30), (cx + 168, cy - 34)], INK, 20)
    poly(d, [(cx + 162, cy - 64), (cx + 224, cy - 108),
             (cx + 224, cy - 4), (cx + 162, cy - 20)], TEAL, INK, 7)
    ell(d, cx + 224, cy - 56, 16, 52, (16, 120, 114), INK, 6)
    # sound waves bouncing off the paw over the ear
    for rr in (34, 62, 90):
        d.arc(cx + 230, cy - 56, rr, rr * 0.9, -50, 50, GOLD, 11)
    # other arm banging a frying pan with a spoon, inside the frame
    d.line([(cx - 128, cy + 34), (cx - 152, cy - 40)], INK, 20)
    circ(d, cx - 152, cy - 84, 50, (90, 96, 120), INK, 7)
    circ(d, cx - 152, cy - 84, 35, (150, 158, 182))
    d.line([(cx - 112, cy - 132), (cx - 56, cy - 188)], (150, 158, 182), 13)
    ell(d, cx - 48, cy - 196, 20, 13, (190, 198, 216), INK, 5)
    # tipped water bucket on the floor: already tried that
    poly(d, [(330, 918), (392, 896), (404, 946), (342, 962)], TEAL, INK, 6)
    ell(d, 398, 920, 14, 27, (16, 120, 114), INK, 5)
    ell(d, 448, 956, 58, 13, SWEAT)
    for x, y in [(424, 936), (462, 928), (492, 946)]:
        circ(d, x, y, 8, SWEAT)


def main():
    d = Canvas(2 * W, 2 * W, NIGHT_TOP)
    background(d)
    bed_and_cat(d)
    clock(d)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(d.downscale_png())
    print(path)


if __name__ == "__main__":
    main()
