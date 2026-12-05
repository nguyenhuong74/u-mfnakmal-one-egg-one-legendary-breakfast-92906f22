#!/usr/bin/env python3
"""One Egg, One Legendary Breakfast.

A single fried egg stretched into a full breakfast: crispy potato hash,
buttered toast soldiers, roasted tomatoes, saucy beans, mushrooms,
sausage and greens on one generous plate. Drawn procedurally with the
Python standard library only; deterministic output, 1024x1024 PNG.
"""
import math
import os
import random
import struct
import zlib

W = H = 1024
RNG = random.Random(20261206)
BUF = bytearray(W * H * 3)


def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else hi if v > hi else v


def mix(a, b, t):
    return (a[0] + (b[0] - a[0]) * t,
            a[1] + (b[1] - a[1]) * t,
            a[2] + (b[2] - a[2]) * t)


def blend(x, y, c, a=1.0):
    if a <= 0.0 or x < 0 or y < 0 or x >= W or y >= H:
        return
    i = (y * W + x) * 3
    if a >= 1.0:
        BUF[i], BUF[i + 1], BUF[i + 2] = int(c[0]), int(c[1]), int(c[2])
    else:
        BUF[i] = int(BUF[i] + (c[0] - BUF[i]) * a)
        BUF[i + 1] = int(BUF[i + 1] + (c[1] - BUF[i + 1]) * a)
        BUF[i + 2] = int(BUF[i + 2] + (c[2] - BUF[i + 2]) * a)


def ellipse(cx, cy, rx, ry, c, alpha=1.0, angle=0.0, c2=None, soft=1.6):
    """Filled ellipse, optionally rotated, with a vertical colour gradient
    (c at the top, c2 at the bottom) and a soft anti-aliased edge."""
    ca, sa = math.cos(angle), math.sin(angle)
    ext = max(rx, ry) + 3
    x0, x1 = int(cx - ext), int(cx + ext) + 1
    y0, y1 = int(cy - ext), int(cy + ext) + 1
    edge = soft / min(rx, ry)
    for y in range(max(0, y0), min(H, y1)):
        dy = y - cy
        for x in range(max(0, x0), min(W, x1)):
            dx = x - cx
            u = (dx * ca + dy * sa) / rx
            v = (-dx * sa + dy * ca) / ry
            q = u * u + v * v
            if q > 1.15:
                continue
            a = alpha * clamp((1.0 - math.sqrt(q)) / edge + 0.5)
            if a <= 0.003:
                continue
            col = mix(c, c2, clamp(v * 0.5 + 0.5)) if c2 else c
            blend(x, y, col, a)


def rrect(cx, cy, w, h, r, c, alpha=1.0, angle=0.0, c2=None):
    """Rounded rectangle via signed distance, optionally rotated."""
    ca, sa = math.cos(angle), math.sin(angle)
    ext = math.hypot(w, h) / 2 + 3
    hw, hh = w / 2 - r, h / 2 - r
    for y in range(max(0, int(cy - ext)), min(H, int(cy + ext) + 1)):
        dy = y - cy
        for x in range(max(0, int(cx - ext)), min(W, int(cx + ext) + 1)):
            dx = x - cx
            u = abs(dx * ca + dy * sa) - hw
            v = abs(-dx * sa + dy * ca) - hh
            d = math.hypot(max(u, 0.0), max(v, 0.0)) + min(max(u, v), 0.0) - r
            a = alpha * clamp(0.5 - d / 1.6)
            if a <= 0.003:
                continue
            t = clamp(((-dx * sa + dy * ca) / h) + 0.5)
            blend(x, y, mix(c, c2, t) if c2 else c, a)


def capsule(x1, y1, x2, y2, width, c, alpha=1.0):
    """Thick round-capped line segment."""
    ext = width / 2 + 3
    vx, vy = x2 - x1, y2 - y1
    ll = vx * vx + vy * vy or 1.0
    for y in range(max(0, int(min(y1, y2) - ext)), min(H, int(max(y1, y2) + ext) + 1)):
        for x in range(max(0, int(min(x1, x2) - ext)), min(W, int(max(x1, x2) + ext) + 1)):
            t = clamp(((x - x1) * vx + (y - y1) * vy) / ll)
            d = math.hypot(x - (x1 + vx * t), y - (y1 + vy * t))
            a = alpha * clamp(0.5 + (width / 2 - d) / 1.6)
            if a > 0.003:
                blend(x, y, c, a)


def blob(cx, cy, r, wobble, c, alpha=1.0, c2=None, squash=0.86, phase=0.0):
    """Irregular organic blob (egg white, sauce pool) whose radius is
    modulated by a few sine harmonics."""
    ext = r * 1.35 + 3
    for y in range(max(0, int(cy - ext)), min(H, int(cy + ext) + 1)):
        dy = (y - cy) / squash
        for x in range(max(0, int(cx - ext)), min(W, int(cx + ext) + 1)):
            dx = x - cx
            dist = math.hypot(dx, dy)
            ang = math.atan2(dy, dx)
            rr = r * (1.0 + wobble * (0.55 * math.sin(3 * ang + phase)
                                      + 0.32 * math.sin(5 * ang + phase * 2.1)
                                      + 0.20 * math.sin(8 * ang - phase)))
            a = alpha * clamp(0.5 + (rr - dist) / 2.2)
            if a <= 0.003:
                continue
            t = clamp(dy / (r * 1.6) + 0.5)
            blend(x, y, mix(c, c2, t) if c2 else c, a)


def shadow(cx, cy, rx, ry, strength=0.34, angle=0.0):
    ellipse(cx, cy, rx, ry, (38, 20, 10), alpha=strength, angle=angle, soft=26.0)


# ---------------------------------------------------------------- table
def draw_table():
    noise = [RNG.uniform(-7, 7) for _ in range(256 * 256)]
    plank_h = 176
    tones = [(122, 79, 46), (132, 86, 50), (116, 73, 42),
             (138, 90, 53), (124, 80, 47), (130, 84, 49)]
    for y in range(H):
        plank = (y // plank_h) % len(tones)
        base = tones[plank]
        seam = 1.0 - 0.55 * math.exp(-((y % plank_h) ** 2) / 18.0)
        light = 1.06 - 0.20 * (y / H)
        row = y * W * 3
        nrow = (y & 255) * 256
        for x in range(W):
            grain = math.sin(x * 0.011 + plank * 7.3
                             + 2.6 * math.sin(y * 0.045 + plank)) * 6.0
            grain += math.sin(x * 0.055 + y * 0.21) * 2.2
            n = noise[nrow + (x & 255)]
            f = seam * light
            i = row + x * 3
            BUF[i] = int(clamp((base[0] + grain + n) * f, 0, 255))
            BUF[i + 1] = int(clamp((base[1] + grain * 0.8 + n) * f, 0, 255))
            BUF[i + 2] = int(clamp((base[2] + grain * 0.55 + n * 0.7) * f, 0, 255))
    # a few knots and long grain streaks
    for kx, ky in ((150, 700), (880, 250), (760, 940), (90, 330)):
        for k in range(5, 0, -1):
            ellipse(kx, ky, k * 7.5, k * 4.6, (96, 58, 32), alpha=0.16)
        ellipse(kx, ky, 7, 4.5, (70, 40, 22), alpha=0.55)
    for _ in range(46):
        y = RNG.uniform(0, H)
        x = RNG.uniform(-60, W - 240)
        capsule(x, y, x + RNG.uniform(140, 330), y + RNG.uniform(-5, 5),
                RNG.uniform(1.2, 2.6), (92, 56, 30), alpha=0.13)


def draw_napkin_and_plate():
    # teal linen napkin peeking out at lower-left, with woven stripes
    shadow(330, 760, 330, 250, 0.30, angle=0.42)
    rrect(320, 742, 560, 420, 18, (43, 96, 96), angle=0.42, c2=(30, 72, 76))
    ca, sa = math.cos(0.42), math.sin(0.42)
    for off in range(-190, 200, 26):
        x1, y1 = 320 - ca * 270 - sa * off, 742 - sa * 270 + ca * off
        x2, y2 = 320 + ca * 270 - sa * off, 742 + sa * 270 + ca * off
        capsule(x1, y1, x2, y2, 2.0, (58, 118, 114), alpha=0.35)
    for off in (-168, -150):
        x1, y1 = 320 - ca * 270 - sa * off, 742 - sa * 270 + ca * off
        x2, y2 = 320 + ca * 270 - sa * off, 742 + sa * 270 + ca * off
        capsule(x1, y1, x2, y2, 7.0, (214, 164, 92), alpha=0.8)

    # plate: soft shadow, cream rim, inner well
    shadow(522, 556, 392, 386, 0.40)
    ellipse(500, 528, 384, 384, (246, 238, 222), c2=(214, 198, 172))
    ellipse(500, 528, 356, 356, (238, 228, 208), c2=(206, 190, 162))
    ellipse(500, 528, 322, 322, (250, 244, 230), c2=(224, 210, 184))
    ellipse(500, 528, 322, 322, (190, 168, 138), alpha=0.18, soft=30.0)
    # rim highlight arc, upper left where the morning light falls
    for k in range(46):
        a = math.radians(150 + k * 2.1)
        ellipse(500 + 368 * math.cos(a), 528 + 368 * math.sin(a), 13, 5,
                (255, 252, 242), alpha=0.20, angle=a + math.pi / 2)
    for _ in range(130):  # stoneware speckle on the rim
        a = RNG.uniform(0, 6.283)
        rr = RNG.uniform(330, 376)
        ellipse(500 + rr * math.cos(a), 528 + rr * math.sin(a),
                RNG.uniform(1, 2.4), RNG.uniform(1, 2), (168, 148, 120), alpha=0.35)


# ---------------------------------------------------------------- food, part 1
def draw_toast():
    """Two buttered toast slices fanned at the top-right of the plate."""
    for cx, cy, ang in ((676, 330, -0.52), (716, 402, -0.18)):
        shadow(cx + 10, cy + 16, 118, 96, 0.30, angle=ang)
        rrect(cx, cy, 216, 196, 52, (146, 84, 38), angle=ang, c2=(110, 58, 26))
        rrect(cx, cy, 192, 172, 44, (232, 176, 102), angle=ang, c2=(198, 132, 66))
        rrect(cx, cy, 168, 148, 38, (244, 198, 128), angle=ang, c2=(222, 160, 86))
        ca, sa = math.cos(ang), math.sin(ang)
        for off in (-44, 0, 44):  # grill marks
            capsule(cx - ca * 74 - sa * off, cy - sa * 74 + ca * off,
                    cx + ca * 74 - sa * off, cy + sa * 74 + ca * off,
                    13, (196, 126, 58), alpha=0.35)
        # melting butter gloss
        ellipse(cx - 26, cy - 30, 52, 30, (255, 226, 140), alpha=0.38, angle=ang)
        ellipse(cx + 30, cy + 22, 34, 19, (255, 234, 160), alpha=0.28, angle=ang)
        for _ in range(26):  # toasted crumb speckle
            u, v = RNG.uniform(-80, 80), RNG.uniform(-66, 66)
            ellipse(cx + u * ca - v * sa, cy + u * sa + v * ca,
                    RNG.uniform(1.5, 3.4), RNG.uniform(1.2, 2.6),
                    (176, 108, 48), alpha=0.4)


def draw_hash():
    """Crispy potato hash mound, lower-left: plain potatoes stretched far."""
    blob(348, 688, 168, 0.16, (168, 104, 44), c2=(122, 70, 28), squash=0.78, phase=1.3)
    cubes = []
    for _ in range(96):
        a = RNG.uniform(0, 6.283)
        rr = 150 * math.sqrt(RNG.uniform(0, 1))
        cubes.append((348 + rr * math.cos(a), 688 + rr * 0.74 * math.sin(a)))
    cubes.sort(key=lambda p: p[1])
    golds = [((238, 182, 96), (196, 128, 54)), ((226, 160, 76), (178, 106, 40)),
             ((246, 198, 116), (210, 146, 66)), ((214, 140, 62), (160, 92, 34))]
    for cx, cy in cubes:
        s = RNG.uniform(30, 48)
        ang = RNG.uniform(-0.7, 0.7)
        top, side = golds[RNG.randrange(len(golds))]
        rrect(cx, cy + 5, s, s * 0.82, 9, side, angle=ang)
        rrect(cx, cy, s, s * 0.82, 9, top, angle=ang,
              c2=mix(top, side, 0.55))
        ellipse(cx - s * 0.16, cy - s * 0.18, s * 0.22, s * 0.12,
                (255, 226, 160), alpha=0.5, angle=ang)
    for _ in range(34):  # caramelised onion + pepper flecks
        a = RNG.uniform(0, 6.283)
        rr = 148 * math.sqrt(RNG.uniform(0, 1))
        x, y = 348 + rr * math.cos(a), 688 + rr * 0.74 * math.sin(a)
        if RNG.random() < 0.55:
            capsule(x, y, x + RNG.uniform(-16, 16), y + RNG.uniform(-7, 7),
                    4.5, (250, 222, 178), alpha=0.75)
        else:
            ellipse(x, y, 4.6, 3.2, RNG.choice([(196, 58, 38), (74, 128, 52)]),
                    alpha=0.9, angle=RNG.uniform(0, 3))


def draw_sausages():
    """Two browned sausage links curving down the left of the plate."""
    for x0, lean in ((252, -14), (300, 10)):
        pts = [(x0 + lean * math.sin(t * 2.4), 372 + t * 196)
               for t in [i / 22 for i in range(23)]]
        for x, y in pts:
            ellipse(x + 7, y + 10, 27, 27, (60, 32, 14), alpha=0.20, soft=9.0)
        for x, y in pts:
            ellipse(x, y, 26, 26, (168, 92, 52), c2=(122, 58, 30))
        for x, y in pts[::2]:  # glossy highlight stripe
            ellipse(x - 9, y - 6, 8, 13, (232, 164, 108), alpha=0.55)
        for t in (0.22, 0.48, 0.74):  # char marks
            x = x0 + lean * math.sin(t * 2.4)
            y = 372 + t * 196
            capsule(x - 17, y - 8, x + 15, y + 10, 7, (92, 44, 22), alpha=0.55)


# ---------------------------------------------------------------- food, part 2
def draw_tomatoes():
    """Roasted tomato halves, top-left, glossy with seed pockets."""
    for cx, cy, r in ((392, 330, 74), (478, 282, 58)):
        shadow(cx + 8, cy + 13, r, r * 0.92, 0.28)
        ellipse(cx, cy, r, r * 0.94, (178, 44, 30), c2=(138, 28, 20))
        ellipse(cx, cy, r * 0.88, r * 0.82, (216, 70, 42), c2=(182, 44, 28))
        ellipse(cx, cy, r * 0.70, r * 0.64, (232, 102, 62), c2=(204, 66, 38))
        for k in range(6):  # seed pockets around the core
            a = k * 1.047 + cx * 0.01
            px, py = cx + r * 0.44 * math.cos(a), cy + r * 0.40 * math.sin(a)
            ellipse(px, py, r * 0.20, r * 0.13, (244, 150, 96),
                    alpha=0.9, angle=a)
            ellipse(px, py, r * 0.07, r * 0.045, (252, 214, 150), angle=a)
        ellipse(cx, cy, r * 0.16, r * 0.14, (238, 128, 80))
        ellipse(cx - r * 0.34, cy - r * 0.40, r * 0.30, r * 0.15,
                (255, 196, 160), alpha=0.55, angle=-0.5)
        for _ in range(9):  # charred skin flecks
            a = RNG.uniform(0, 6.283)
            ellipse(cx + r * 0.9 * math.cos(a), cy + r * 0.84 * math.sin(a),
                    RNG.uniform(3, 7), RNG.uniform(2, 4), (110, 30, 18), alpha=0.6)


def draw_beans():
    """Saucy beans, lower-right: the plain store-cupboard stretch."""
    blob(662, 700, 138, 0.15, (168, 66, 34), c2=(128, 44, 22),
         squash=0.80, phase=2.6)
    blob(662, 692, 118, 0.15, (188, 82, 40), c2=(148, 56, 28),
         squash=0.80, phase=2.6)
    beans = []
    for _ in range(74):
        a = RNG.uniform(0, 6.283)
        rr = 124 * math.sqrt(RNG.uniform(0, 1))
        beans.append((662 + rr * math.cos(a), 694 + rr * 0.76 * math.sin(a)))
    beans.sort(key=lambda p: p[1])
    for cx, cy in beans:
        ang = RNG.uniform(0, 3.14)
        tone = RNG.choice([((238, 206, 164), (206, 164, 112)),
                           ((228, 188, 140), (192, 146, 96)),
                           ((244, 218, 182), (216, 178, 128))])
        ellipse(cx + 2, cy + 4, 21, 14, (110, 40, 20), alpha=0.45, angle=ang)
        ellipse(cx, cy, 21, 14, tone[0], c2=tone[1], angle=ang)
        ellipse(cx - 6, cy - 5, 8, 4, (255, 240, 214), alpha=0.65, angle=ang)
    ellipse(612, 640, 58, 22, (255, 176, 120), alpha=0.28, angle=-0.4)


def draw_mushrooms_and_greens():
    """Sliced mushrooms top-centre and wilted spinach leaves as a bed."""
    leaf_spots = [(402, 448, 0.6), (618, 438, -0.5), (330, 566, 1.2),
                  (672, 566, -1.1), (500, 668, 0.2), (398, 640, -0.8),
                  (612, 644, 0.9), (318, 440, 0.3)]
    for cx, cy, ang in leaf_spots:
        ellipse(cx + 4, cy + 7, 58, 26, (30, 60, 26), alpha=0.30,
                angle=ang, soft=8.0)
        ellipse(cx, cy, 58, 26, (62, 128, 58), c2=(38, 92, 42), angle=ang)
        ellipse(cx, cy, 46, 18, (82, 150, 70), c2=(52, 112, 52), angle=ang)
        ca, sa = math.cos(ang), math.sin(ang)
        capsule(cx - ca * 48, cy - sa * 48, cx + ca * 48, cy + sa * 48,
                3.4, (150, 196, 120), alpha=0.8)
    for cx, cy, ang in ((548, 330, 0.4), (600, 386, -0.7), (512, 392, 1.1)):
        shadow(cx + 6, cy + 10, 44, 34, 0.26, angle=ang)
        ellipse(cx, cy, 46, 36, (172, 124, 82), c2=(132, 90, 54), angle=ang)
        ellipse(cx, cy, 36, 27, (226, 194, 152), c2=(196, 158, 112), angle=ang)
        ellipse(cx, cy + 4, 17, 12, (140, 98, 62), alpha=0.9, angle=ang)
        ellipse(cx - 14, cy - 13, 15, 7, (250, 236, 210), alpha=0.6, angle=ang)


def draw_egg():
    """THE one egg: lacy crisped white, glossy jammy yolk, chilli crisp."""
    cx, cy = 500, 528
    shadow(cx + 12, cy + 20, 196, 158, 0.32)
    # crispy golden lace fringe first, slightly larger than the white
    blob(cx, cy, 183, 0.19, (206, 138, 62), c2=(168, 98, 36),
         squash=0.84, phase=0.7)
    blob(cx, cy, 176, 0.16, (252, 246, 232), c2=(238, 222, 192),
         squash=0.84, phase=0.7)
    blob(cx - 18, cy - 14, 138, 0.13, (255, 251, 242), c2=(246, 234, 208),
         squash=0.84, phase=1.9)
    for _ in range(24):  # browned bubbles in the white
        a = RNG.uniform(0, 6.283)
        rr = RNG.uniform(112, 168)
        ellipse(cx + rr * math.cos(a), cy + rr * 0.82 * math.sin(a),
                RNG.uniform(3, 7), RNG.uniform(2.4, 5),
                (222, 172, 104), alpha=RNG.uniform(0.18, 0.4))
    # yolk: domed, deep orange, wet gloss
    ellipse(cx + 6, cy + 12, 92, 84, (196, 104, 20), alpha=0.35, soft=12.0)
    ellipse(cx, cy, 90, 83, (252, 168, 44), c2=(232, 116, 16))
    ellipse(cx - 14, cy - 18, 62, 52, (255, 190, 66), c2=(248, 148, 32))
    ellipse(cx - 30, cy - 36, 30, 17, (255, 240, 196), alpha=0.85, angle=-0.45)
    ellipse(cx - 38, cy - 42, 13, 7, (255, 255, 248), alpha=0.95, angle=-0.45)
    ellipse(cx + 34, cy + 40, 26, 12, (255, 206, 110), alpha=0.45, angle=-0.5)
    # chilli-crisp oil dots + flakes, cracked pepper, chives
    for _ in range(20):
        a = RNG.uniform(0, 6.283)
        rr = RNG.uniform(98, 164)
        x, y = cx + rr * math.cos(a), cy + rr * 0.82 * math.sin(a)
        ellipse(x, y, RNG.uniform(4, 9), RNG.uniform(3, 6),
                (206, 70, 24), alpha=0.32)
        ellipse(x, y, RNG.uniform(1.6, 3), RNG.uniform(1.2, 2.2),
                (150, 40, 18), alpha=0.9)
    for _ in range(46):
        a = RNG.uniform(0, 6.283)
        rr = RNG.uniform(20, 166)
        ellipse(cx + rr * math.cos(a), cy + rr * 0.82 * math.sin(a),
                RNG.uniform(1.2, 2.4), RNG.uniform(1, 2), (52, 38, 30), alpha=0.85)
    for _ in range(26):
        a = RNG.uniform(0, 6.283)
        rr = RNG.uniform(70, 162)
        x, y = cx + rr * math.cos(a), cy + rr * 0.82 * math.sin(a)
        ang = RNG.uniform(0, 3.14)
        capsule(x - 6 * math.cos(ang), y - 6 * math.sin(ang),
                x + 6 * math.cos(ang), y + 6 * math.sin(ang),
                3.6, (66, 150, 62), alpha=0.95)


# ---------------------------------------------------------------- styling
def draw_mug_and_fork():
    """Coffee mug top-left corner and a fork resting right of the plate."""
    shadow(128, 142, 96, 92, 0.38)
    for k in range(26):  # handle, drawn as an arc of discs
        a = -1.15 + k * (2.3 / 25)
        ellipse(196 + 40 * math.cos(a), 128 + 52 * math.sin(a), 13, 13,
                (36, 84, 88), c2=(24, 62, 68))
    ellipse(122, 128, 94, 94, (48, 108, 110), c2=(30, 76, 82))
    ellipse(122, 128, 80, 80, (238, 230, 214), c2=(210, 198, 176))
    ellipse(122, 128, 71, 71, (74, 44, 26), c2=(46, 26, 14))
    ellipse(104, 106, 40, 26, (122, 80, 48), alpha=0.55, angle=-0.5)
    ellipse(92, 96, 18, 9, (196, 152, 108), alpha=0.6, angle=-0.5)
    for k in range(20):  # crema swirl
        a = k * 0.42
        rr = 8 + k * 2.1
        ellipse(122 + rr * math.cos(a), 128 + rr * 0.9 * math.sin(a),
                8.5, 5.0, (168, 118, 74), alpha=0.32, angle=a)

    # fork: handle, neck and four tines, brushed steel
    fx = 934
    capsule(fx + 8, 470, fx + 16, 806, 30, (60, 34, 16), alpha=0.25)
    rrect(fx, 668, 34, 300, 16, (196, 200, 206), c2=(140, 146, 156))
    rrect(fx - 6, 668, 10, 286, 5, (232, 236, 240), alpha=0.8)
    rrect(fx, 492, 52, 66, 14, (188, 192, 200), c2=(138, 144, 154))
    for off in (-19, -6.5, 6.5, 19):
        rrect(fx + off, 408, 8.5, 118, 4, (202, 206, 212), c2=(150, 156, 166))
        rrect(fx + off - 1.6, 408, 2.6, 110, 1.3, (238, 242, 246), alpha=0.85)


def draw_steam_and_scatter():
    """Steam wisps over the egg and mug; herbs and salt on the table."""
    for base_x, base_y, height, sway in ((452, 452, 210, 26),
                                         (548, 438, 240, 32),
                                         (500, 470, 170, 20),
                                         (122, 62, 90, 14)):
        steps = 30
        for k in range(steps):
            t = k / steps
            x = base_x + sway * math.sin(t * 5.2 + base_x)
            y = base_y - height * t
            r = 9 + 30 * t
            ellipse(x, y, r, r * 1.35, (255, 252, 246),
                    alpha=0.11 * (1 - t) + 0.02, soft=14.0)
    for _ in range(40):  # chopped herbs scattered on the table
        x, y = RNG.uniform(40, 984), RNG.uniform(40, 984)
        if math.hypot(x - 500, y - 528) < 400 or math.hypot(x - 122, y - 128) < 120:
            continue
        ang = RNG.uniform(0, 3.14)
        capsule(x - 5 * math.cos(ang), y - 5 * math.sin(ang),
                x + 5 * math.cos(ang), y + 5 * math.sin(ang),
                3.2, (70, 140, 60), alpha=0.85)
    for _ in range(26):  # flaky salt catching the light
        x, y = RNG.uniform(60, 964), RNG.uniform(60, 964)
        if math.hypot(x - 500, y - 528) < 396:
            continue
        ellipse(x, y, RNG.uniform(1.6, 3), RNG.uniform(1.2, 2.2),
                (255, 250, 238), alpha=0.8)


def finish_light():
    """Warm morning light from the upper left, gentle vignette, and a
    slight colour quantise so the PNG stays comfortably small."""
    for y in range(H):
        row = y * W * 3
        dy = (y - 500) / 720.0
        for x in range(W):
            dx = (x - 470) / 720.0
            vig = 1.0 - 0.30 * clamp(dx * dx + dy * dy - 0.32)
            warm = 1.0 + 0.07 * clamp(1.0 - (x + y) / 1500.0)
            i = row + x * 3
            BUF[i] = int(clamp(BUF[i] * vig * warm, 0, 255)) & 0xFC
            BUF[i + 1] = int(clamp(BUF[i + 1] * vig * (warm - 0.015), 0, 255)) & 0xFC
            BUF[i + 2] = int(clamp(BUF[i + 2] * vig * (warm - 0.045), 0, 255)) & 0xFC


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += BUF[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(
            ">I", zlib.crc32(body) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    draw_table()
    draw_napkin_and_plate()
    draw_toast()
    draw_hash()
    draw_beans()
    draw_sausages()
    draw_tomatoes()
    draw_mushrooms_and_greens()
    draw_egg()
    draw_mug_and_fork()
    draw_steam_and_scatter()
    finish_light()
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
