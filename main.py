#!/usr/bin/env python3
"""Rain Starts the Second the Laundry Goes Out.

One cartoon frame drawn entirely in code: a smug cloud that has clearly
been waiting, rain aimed only at the fresh laundry, the owner frozen
mid-peg with a raindrop on her nose, and a cat who came prepared.

Pure standard library only (the grader image has no Pillow): a small
scanline rasterizer renders at 2x and box-downsamples, then a hand
written PNG encoder (zlib + struct) writes /output/entry.png.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2
IW, IH = W * SS, H * SS
px = bytearray(IW * IH * 3)

INK = (38, 50, 56)
WHITE = (255, 255, 255)


def _span(y, x0, x1, color):
    if y < 0 or y >= IH:
        return
    x0 = max(0, int(x0))
    x1 = min(IW - 1, int(x1))
    if x1 < x0:
        return
    i = (y * IW + x0) * 3
    px[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def _span_alpha(y, x0, x1, color, a):
    if y < 0 or y >= IH:
        return
    x0 = max(0, int(x0))
    x1 = min(IW - 1, int(x1))
    ia = 1.0 - a
    r, g, b = color
    i = (y * IW + x0) * 3
    for _ in range(x0, x1 + 1):
        px[i] = int(px[i] * ia + r * a)
        px[i + 1] = int(px[i + 1] * ia + g * a)
        px[i + 2] = int(px[i + 2] * ia + b * a)
        i += 3


def rect(x, y, w, h, color):
    for yy in range(int(y * SS), int((y + h) * SS)):
        _span(yy, x * SS, (x + w) * SS - 1, color)


def ellipse(cx, cy, rx, ry, color, alpha=None):
    y0, y1 = int((cy - ry) * SS), int((cy + ry) * SS)
    for yy in range(y0, y1 + 1):
        t = ((yy / SS) - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        if alpha is None:
            _span(yy, (cx - dx) * SS, (cx + dx) * SS, color)
        else:
            _span_alpha(yy, (cx - dx) * SS, (cx + dx) * SS, color, alpha)


def ring(cx, cy, rx, ry, wdt, color):
    y0, y1 = int((cy - ry) * SS), int((cy + ry) * SS)
    irx, iry = max(1, rx - wdt), max(1, ry - wdt)
    for yy in range(y0, y1 + 1):
        t = ((yy / SS) - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        ti = ((yy / SS) - cy) / iry
        if abs(ti) < 1:
            di = irx * math.sqrt(1 - ti * ti)
            _span(yy, (cx - dx) * SS, (cx - di) * SS, color)
            _span(yy, (cx + di) * SS, (cx + dx) * SS, color)
        else:
            _span(yy, (cx - dx) * SS, (cx + dx) * SS, color)


def poly(points, color, alpha=None):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    n = len(pts)
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= yy < y1) or (y1 <= yy < y0):
                nodes.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            if alpha is None:
                _span(yy, nodes[i], nodes[i + 1], color)
            else:
                _span_alpha(yy, nodes[i], nodes[i + 1], color, alpha)


def line(x0, y0, x1, y1, wdt, color):
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln * wdt / 2, dx / ln * wdt / 2
    poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
          (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], color)
    ellipse(x0, y0, wdt / 2, wdt / 2, color)
    ellipse(x1, y1, wdt / 2, wdt / 2, color)


def outline(points, wdt, color=INK, close=True):
    seq = list(points) + ([points[0]] if close else [])
    for (x0, y0), (x1, y1) in zip(seq, seq[1:]):
        line(x0, y0, x1, y1, wdt, color)


def arc(cx, cy, rx, ry, a0, a1, wdt, color):
    steps = max(8, int(abs(a1 - a0) * 40))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], wdt, color)
        prev = p


def curve(p0, p1, p2, wdt, color):
    prev = None
    for i in range(41):
        t = i / 40
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        if prev:
            line(prev[0], prev[1], x, y, wdt, color)
        prev = (x, y)


def drop(cx, cy, s, color=(84, 172, 235)):
    pts = []
    for i in range(25):
        a = math.pi * i / 24
        pts.append((cx + s * 0.62 * math.sin(a), cy + s * 0.55 * math.cos(a)))
    poly([(cx, cy - s)] + pts, color)
    ellipse(cx - s * 0.22, cy + s * 0.18, s * 0.14, s * 0.24, (210, 240, 255))


def peg(x, y, color, tilt=0):
    c, s = math.cos(tilt), math.sin(tilt)
    pts = []
    for dx, dy in [(-7, -20), (7, -20), (5, 22), (-5, 22)]:
        pts.append((x + dx * c - dy * s, y + dx * s + dy * c))
    poly(pts, color)
    outline(pts, 3.5)
    line(x - 7 * c, y - 2, x + 7 * c, y - 2, 3, INK)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---------------------------------------------------------------- sky
for yy in range(H):
    t = yy / H
    col = lerp((96, 186, 245), (219, 245, 255), min(1.0, t * 1.5))
    rect(0, yy, W, 1, col)

# sun, top-left, minding its own business
for i in range(12):
    a = i * math.pi / 6 + 0.25
    line(118 + 92 * math.cos(a), 118 + 92 * math.sin(a),
         118 + 128 * math.cos(a), 118 + 128 * math.sin(a), 13, (255, 196, 0))
ellipse(118, 118, 82, 82, (255, 213, 64))
ring(118, 118, 82, 82, 6, (230, 150, 0))
# sunglasses, smug little whistle mouth
ellipse(88, 108, 27, 20, INK)
ellipse(150, 108, 27, 20, INK)
line(112, 102, 126, 102, 7, INK)
line(62, 100, 40, 88, 7, INK)
line(176, 100, 198, 88, 7, INK)
ellipse(80, 100, 9, 6, (140, 200, 230))
ellipse(142, 100, 9, 6, (140, 200, 230))
ring(122, 152, 13, 11, 5, (180, 110, 0))
ellipse(66, 146, 15, 10, (255, 170, 90))
ellipse(176, 146, 15, 10, (255, 170, 90))

# one innocent white cloud drifting away from the scene
for cx, cy, rx, ry in [(296, 74, 46, 26), (336, 62, 36, 30), (262, 84, 32, 22)]:
    ellipse(cx, cy, rx, ry, WHITE)
ellipse(298, 90, 58, 20, WHITE)

# fleeing birds
for bx, by, s in [(905, 92, 20), (955, 140, 15), (862, 150, 13)]:
    arc(bx - s, by, s, s * 0.7, math.pi * 1.08, math.pi * 1.92, 5, INK)
    arc(bx + s, by, s, s * 0.7, math.pi * 1.08, math.pi * 1.92, 5, INK)

# ---------------------------------------------------------------- yard
# fence
rect(0, 618, W, 216, (222, 184, 135))
for x in range(0, W + 86, 86):
    rect(x, 618, 5, 216, (190, 148, 98))
    poly([(x, 618), (x + 43, 592), (x + 86, 618)], (222, 184, 135))
rect(0, 668, W, 12, (196, 156, 104))
rect(0, 782, W, 12, (196, 156, 104))
# grass
for yy in range(834, H):
    rect(0, yy, W, 1, lerp((110, 196, 92), (66, 158, 66), (yy - 834) / 190))
# the cloud's shadow covers only the laundry side of the yard
poly([(330, 834), (1024, 834), (1024, 1024), (520, 1024)], (40, 90, 70), alpha=0.28)
poly([(430, 618), (1024, 618), (1024, 834), (430, 834)], (70, 90, 110), alpha=0.13)
# dry-side flowers, still enjoying the sun
for fx, fy, col in [(60, 920, (255, 105, 150)), (130, 968, (255, 210, 60)),
                    (330, 985, (190, 130, 255)), (42, 985, (255, 140, 80))]:
    line(fx, fy + 34, fx, fy, 5, (46, 130, 52))
    for i in range(6):
        a = i * math.pi / 3
        ellipse(fx + 13 * math.cos(a), fy + 13 * math.sin(a), 11, 11, col)
    ellipse(fx, fy, 9, 9, (255, 240, 170))
# grass tufts
for gx, gy in [(90, 880), (300, 905), (470, 950), (620, 905), (880, 960),
               (980, 900), (210, 1000), (760, 1005)]:
    for d in (-14, 0, 14):
        curve((gx, gy), (gx + d, gy - 22), (gx + d * 1.7, gy - 38), 4, (52, 146, 60))

# ---------------------------------------------------------------- rain (back layer)
RAIN = (110, 196, 245)
back_drops = [(392, 300), (470, 268), (545, 322), (620, 282), (700, 330),
               (782, 292), (855, 340), (430, 420), (660, 440), (820, 470),
               (520, 500), (745, 520), (905, 420), (360, 520),
               (348, 282), (425, 330), (505, 292), (582, 338), (662, 300),
               (742, 344), (818, 306), (892, 288), (388, 470), (478, 462),
               (572, 520), (706, 470), (862, 540), (318, 420)]
for x, y in back_drops:
    line(x, y, x - 16, y + 52, 7, RAIN)
for x, y, s in [(505, 368, 20), (735, 398, 24), (880, 330, 18), (612, 470, 17)]:
    drop(x, y, s)

# ---------------------------------------------------------------- clothesline
for pole_x in (78, 946):
    rect(pole_x - 9, 330, 18, 520, (120, 82, 52))
    rect(pole_x - 9, 330, 6, 520, (150, 108, 70))
    line(pole_x - 52, 368, pole_x + 52, 368, 13, (120, 82, 52))
    ellipse(pole_x, 326, 14, 14, (120, 82, 52))
curve((78, 356), (512, 428), (946, 356), 6, INK)


def line_y(x):
    t = (x - 78) / (946 - 78)
    return (1 - t) ** 2 * 356 + 2 * (1 - t) * t * 428 + t * t * 356


# --- white sheet, already blotchy
sheet = [(128, line_y(128)), (332, line_y(332)), (340, 596), (292, 572),
         (238, 604), (186, 576), (132, 600)]
poly(sheet, (250, 252, 255))
for cx, cy, rx, ry in [(190, 470, 52, 66), (228, 442, 40, 48), (162, 516, 36, 42),
                       (282, 520, 44, 52), (306, 486, 30, 38), (238, 410, 36, 30),
                       (206, 396, 24, 20)]:
    ellipse(cx, cy, rx, ry, (140, 182, 222), alpha=0.42)
outline(sheet, 6)
line(150, 420, 320, 408, 4, (205, 220, 235))
line(148, 540, 322, 528, 4, (205, 220, 235))
peg(150, line_y(150) + 4, (255, 209, 60), 0.1)
peg(312, line_y(312) + 4, (255, 105, 150), -0.1)

# --- red t-shirt
shirt = [(392, line_y(392)), (452, line_y(452)), (512, line_y(512) + 26),
         (478, 470), (472, 592), (376, 592), (370, 470), (336, line_y(392) + 40)]
poly(shirt, (238, 72, 72))
ellipse(424, 520, 46, 52, (160, 60, 80), alpha=0.5)
line(378, 478, 470, 478, 13, WHITE)
line(378, 512, 470, 512, 13, (255, 213, 64))
arc(424, line_y(424) + 2, 34, 26, 0.15 * math.pi, 0.85 * math.pi, 7, (170, 40, 40))
outline(shirt, 6)
peg(398, line_y(398) + 4, (80, 200, 220))
peg(452, line_y(452) + 4, (255, 209, 60))

# --- teal dress
dress = [(548, line_y(548)), (612, line_y(612)), (632, 452), (668, 612),
         (596, 588), (524, 614), (530, 452)]
poly(dress, (0, 172, 178))
for cx, cy in [(570, 500), (618, 540), (560, 566), (606, 478)]:
    ellipse(cx, cy, 13, 13, (255, 255, 255), alpha=0.8)
ellipse(596, 560, 52, 42, (0, 110, 130), alpha=0.45)
outline(dress, 6)
peg(556, line_y(556) + 4, (255, 105, 150))
peg(606, line_y(606) + 4, (140, 220, 120))

# --- jeans
jeans = [(686, line_y(686)), (792, line_y(792)), (802, 576), (754, 582),
         (740, 518), (726, 582), (676, 576)]
poly(jeans, (62, 104, 196))
rect(684, line_y(686), 110, 30, (48, 82, 160))
for cx, cy in [(712, 540), (772, 548)]:
    ellipse(cx, cy, 24, 32, (40, 70, 140), alpha=0.55)
line(740, 518, 740, 452, 5, (255, 190, 80))
outline(jeans, 6)
peg(696, line_y(696) + 4, (255, 209, 60))
peg(782, line_y(782) + 4, (80, 200, 220))

# --- pink polka-dot briefs, the last thing pegged
briefs = [(824, line_y(824)), (922, line_y(922)), (918, 452), (874, 496),
          (830, 452)]
poly(briefs, (255, 140, 190))
rect(824, line_y(824), 98, 24, (255, 255, 255))
for cx, cy in [(852, 430), (892, 424), (872, 458), (842, 462), (904, 452)]:
    ellipse(cx, cy, 10, 10, WHITE)
ellipse(874, 448, 30, 26, (210, 90, 150), alpha=0.45)
outline(briefs, 6)
peg(838, line_y(838) + 4, (140, 220, 120))
peg(908, line_y(908) + 4, (255, 209, 60))

# drips off every hem
for x, y in [(238, 612), (424, 604), (596, 620), (706, 590), (776, 590), (874, 506)]:
    line(x, y, x, y + 26, 5, RAIN)
    drop(x, y + 44, 13)

# ---------------------------------------------------------------- the cloud
CLOUD = (84, 106, 124)
CLOUD_D = (62, 82, 100)
for cx, cy, rx, ry in [(470, 168, 168, 104), (618, 128, 178, 118),
                       (762, 172, 150, 100), (392, 208, 104, 72),
                       (838, 216, 96, 66)]:
    ellipse(cx, cy, rx, ry, CLOUD)
rect(360, 168, 540, 84, CLOUD)
ellipse(620, 252, 280, 44, CLOUD_D)
ellipse(620, 238, 280, 42, CLOUD)
# pale belly highlight
ellipse(520, 120, 150, 52, (122, 146, 166), alpha=0.7)
ellipse(716, 104, 110, 42, (122, 146, 166), alpha=0.6)
# smug face: half-lidded eyes looking down at the laundry, big smirk
for ex in (556, 672):
    ellipse(ex, 196, 34, 30, WHITE)
    ellipse(ex - 4, 208, 13, 15, INK)
    ellipse(ex - 8, 202, 4, 5, WHITE)
    poly([(ex - 38, 168), (ex + 38, 168), (ex + 38, 192), (ex - 38, 192)], CLOUD)
    line(ex - 38, 192, ex + 38, 192, 8, INK)
arc(556, 158, 40, 20, math.pi * 1.12, math.pi * 1.8, 9, INK)   # raised brow
arc(672, 166, 40, 18, math.pi * 1.2, math.pi * 1.88, 9, INK)
curve((566, 246), (628, 282), (700, 240), 10, INK)              # smirk
line(700, 240, 716, 228, 10, INK)
ellipse(492, 232, 26, 15, (240, 150, 160), alpha=0.65)
ellipse(742, 232, 26, 15, (240, 150, 160), alpha=0.65)

# ---------------------------------------------------------------- owner
SKIN = (246, 184, 138)
HAIR = (84, 50, 36)
# legs and shoes
poly([(656, 852), (716, 852), (712, 972), (652, 972)], (66, 92, 160))
poly([(724, 852), (788, 852), (800, 972), (736, 972)], (66, 92, 160))
outline([(656, 852), (716, 852), (712, 972), (652, 972)], 5)
outline([(724, 852), (788, 852), (800, 972), (736, 972)], 5)
ellipse(676, 986, 46, 20, (238, 72, 72))
ellipse(776, 986, 46, 20, (238, 72, 72))
outline([(632, 986), (720, 986)], 5)
# raised arm, still holding the peg on the briefs
line(770, 742, 880, 412, 46, SKIN)
line(770, 742, 826, 592, 58, (255, 140, 40))
ellipse(882, 406, 27, 27, SKIN)
for fx, fy in [(860, 382), (880, 374), (902, 382)]:
    line(882, 406, fx, fy, 13, SKIN)
peg(882, 366, (255, 105, 150), 0.2)
# body
body = [(648, 736), (796, 736), (824, 876), (622, 876)]
poly(body, (255, 140, 40))
ellipse(722, 830, 66, 44, (225, 105, 25), alpha=0.6)
outline(body, 6)
ellipse(722, 792, 34, 34, (255, 213, 64))
ring(722, 792, 34, 34, 5, (225, 105, 25))
# lowered arm holding the now-useless empty basket
line(656, 752, 574, 862, 44, SKIN)
line(656, 752, 620, 810, 56, (255, 140, 40))
ellipse(570, 868, 25, 25, SKIN)
arc(520, 906, 74, 62, math.pi, 2 * math.pi, 9, (140, 96, 58))
basket = [(442, 906), (600, 906), (578, 992), (464, 992)]
poly(basket, (196, 148, 92))
for yy in (930, 954, 978):
    line(452, yy, 592, yy, 5, (150, 106, 60))
for xx in (486, 522, 558):
    line(xx, 908, xx - 6, 990, 5, (150, 106, 60))
outline(basket, 6)
rect(436, 892, 170, 22, (170, 122, 70))
outline([(436, 892), (606, 892), (606, 914), (436, 914)], 5)
# neck and head
rect(700, 700, 46, 52, SKIN)
ellipse(723, 622, 104, 112, SKIN)
ellipse(621, 632, 20, 28, SKIN)
ellipse(825, 632, 20, 28, SKIN)
ring(723, 622, 104, 112, 6, INK)
# hair: cap, bun, and one wet strand plastered to her forehead
ellipse(723, 556, 106, 66, HAIR)
ellipse(723, 596, 104, 62, SKIN)
ellipse(723, 532, 108, 52, HAIR)
ellipse(812, 492, 40, 40, HAIR)
ring(812, 492, 40, 40, 5, INK)
arc(660, 560, 62, 34, math.pi * 1.05, math.pi * 1.75, 6, (120, 78, 52))
arc(786, 560, 62, 34, math.pi * 1.25, math.pi * 1.95, 6, (120, 78, 52))
curve((700, 560), (694, 606), (706, 640), 11, HAIR)
peg(640, 522, (80, 200, 220), -0.5)     # spare peg, forgotten in her hair
# face: eyes rolled up at the cloud, mouth a perfect O
for ex in (678, 768):
    ellipse(ex, 630, 30, 36, WHITE)
    ring(ex, 630, 30, 36, 5, INK)
    ellipse(ex - 6, 606, 12, 14, INK)
    ellipse(ex - 10, 600, 4, 5, WHITE)
arc(678, 606, 34, 18, math.pi * 1.1, math.pi * 1.9, 10, HAIR)
arc(768, 606, 34, 18, math.pi * 1.1, math.pi * 1.9, 10, HAIR)
curve((723, 640), (736, 662), (720, 674), 6, (206, 130, 92))
ellipse(723, 712, 27, 34, (122, 42, 48))
ring(723, 712, 27, 34, 5, INK)
ellipse(723, 730, 17, 13, (240, 120, 140))
ellipse(652, 688, 24, 15, (250, 150, 140), alpha=0.75)
ellipse(796, 688, 24, 15, (250, 150, 140), alpha=0.75)
# the first fat drop, splashing right on her forehead
ellipse(723, 578, 20, 12, (84, 172, 235))
ellipse(716, 574, 6, 4, (210, 240, 255))
line(723, 590, 723, 612, 6, (84, 172, 235))   # trickling down toward her nose
drop(688, 520, 17)
drop(762, 512, 14)

# ---------------------------------------------------------------- cat, prepared
CAT = (128, 138, 150)
# umbrella
dome = []
for i in range(25):
    a = math.pi * i / 24
    dome.append((212 + 158 * math.cos(a), 838 - 118 * math.sin(a)))
poly(dome + [(54, 838), (370, 838)], (238, 72, 72))
for i in range(5):
    x = 54 + i * 79
    arc(x + 39, 838, 39, 26, 0, math.pi, 6, (170, 40, 40))
for ang in (0.35, 0.8, 1.57, 2.34, 2.79):
    line(212, 726, 212 + 156 * math.cos(ang), 838 - 116 * math.sin(ang), 5,
         (200, 52, 52))
outline(dome, 6, close=False)
line(212, 726, 212, 700, 8, INK)
ellipse(212, 696, 9, 9, (255, 213, 64))
line(212, 838, 212, 958, 9, (90, 60, 40))
arc(212, 958, 24, 22, 0, math.pi, 9, (90, 60, 40))
# body, tail, head
curve((282, 982), (356, 972), (352, 902), 26, CAT)
curve((282, 982), (356, 972), (352, 902), 26, CAT)
line(330, 930, 356, 922, 10, (90, 100, 112))
ellipse(212, 952, 84, 62, CAT)
ring(212, 952, 84, 62, 5, INK)
ellipse(212, 966, 46, 40, (196, 204, 214))
poly([(150, 856), (164, 806), (196, 842)], CAT)
poly([(274, 856), (260, 806), (228, 842)], CAT)
outline([(150, 856), (164, 806), (196, 842)], 5)
outline([(274, 856), (260, 806), (228, 842)], 5)
poly([(162, 846), (170, 822), (188, 842)], (250, 170, 190))
poly([(262, 846), (254, 822), (236, 842)], (250, 170, 190))
ellipse(212, 884, 68, 58, CAT)
ring(212, 884, 68, 58, 5, INK)
for sx in (188, 212, 236):
    line(sx, 832, sx, 850, 7, (90, 100, 112))
# smug closed eyes: it knew all along
arc(182, 884, 17, 12, math.pi * 0.12, math.pi * 0.88, 7, INK)
arc(242, 884, 17, 12, math.pi * 0.12, math.pi * 0.88, 7, INK)
poly([(204, 902), (220, 902), (212, 912)], (250, 130, 160))
curve((212, 912), (200, 926), (186, 920), 5, INK)
curve((212, 912), (224, 926), (238, 920), 5, INK)
for wy in (900, 914):
    line(150, wy, 108, wy - 6, 4, INK)
    line(274, wy, 316, wy - 6, 4, INK)
ellipse(168, 1004, 30, 14, CAT)
ellipse(256, 1004, 30, 14, CAT)
line(196, 936, 212, 924, 20, CAT)       # paw on the umbrella handle
ellipse(212, 922, 16, 14, CAT)
# drops bouncing off the umbrella
for x, y in [(96, 780), (150, 732), (300, 744), (348, 794)]:
    drop(x, y, 13)

# ---------------------------------------------------------------- puddle + front rain
ellipse(660, 1016, 300, 22, (120, 196, 240), alpha=0.65)
for cx, cy, rx in [(520, 1012, 46), (700, 1018, 60), (860, 1010, 40)]:
    ring(cx, cy, rx, rx * 0.24, 4, (220, 245, 255))
front = [(372, 640), (452, 700), (560, 660), (640, 740), (848, 640),
          (926, 720), (410, 820), (896, 852), (600, 850), (330, 760)]
for x, y in front:
    line(x, y, x - 15, y + 50, 7, RAIN)
for x, y, s in [(486, 618, 18), (812, 566, 16), (356, 700, 15)]:
    drop(x, y, s)


# ---------------------------------------------------------------- output
def downsample():
    out = bytearray(W * H * 3)
    stride = IW * 3
    for y in range(H):
        r0 = (2 * y) * stride
        r1 = r0 + stride
        o = y * W * 3
        for x in range(W):
            i = x * 6
            out[o] = (px[r0 + i] + px[r0 + i + 3] + px[r1 + i] + px[r1 + i + 3]) >> 2
            out[o + 1] = (px[r0 + i + 1] + px[r0 + i + 4] + px[r1 + i + 1] + px[r1 + i + 4]) >> 2
            out[o + 2] = (px[r0 + i + 2] + px[r0 + i + 5] + px[r1 + i + 2] + px[r1 + i + 5]) >> 2
            o += 3
    return out


def chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def main():
    img = downsample()
    raw = b"".join(b"\x00" + bytes(img[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    out = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "wb") as fh:
        fh.write(png)


if __name__ == "__main__":
    main()
