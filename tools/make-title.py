#!/usr/bin/env python3
"""make-title.py - draw the title picture, the menu's logo and the beach under the
menu pages, and pack them.

  build/data/TITTEL.DAT   the picture, 256x256, packed (its own file on the disk)
  build/data/logo.bin     the logo on black, packed (part of the program)
  build/data/beach.bin    the beach at night, 256x48, packed (also part of it)
  build/title.png         the picture, for looking at

All drawn here from curves and shades; colours are blended by dithering. A TIKI
pixel is 4:3, so x counts 4/3 in every distance.

Packed: a byte 1-127: that many bytes follow as they are; 128-255: copy (byte -
125) bytes from an earlier place, how far back in the next two; 0: the end. The
picture is in parts of 2 KB, each with an end: the game draws one, then reads the
next, and a part may copy from what the earlier ones drew.
"""
import math, os, random, sys
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from art_sprites import K, frames
W = H = 256
BAYER = [[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]]
pic = [[0] * W for _ in range(H)]
def ramp(cols, t, x, y):
    """t from 0 to 1 along the colours, dithered between neighbours."""
    v = max(0, min(.9999, t)) * (len(cols) - 1); i = int(v)
    return cols[i + ((v - i) * 16 > BAYER[y % 4][x % 4] + .5)]
def put(x, y, c):
    if 0 <= x < W and 0 <= y < H: pic[y][x] = c
def blob(cx, cy, rx, ry, cols, turn=0, line=12, light=(-.5, -.75)):
    """A rounded, lit ellipse with an outline. Radii in lines."""
    c, s = math.cos(turn), math.sin(turn); m = max(rx, ry) + 2
    for y in range(int(cy - m), int(cy + m) + 1):
        for x in range(int(cx - m), int(cx + m) + 1):
            dx, dy = (x - cx) * 4 / 3, y - cy; u, v = (dx * c + dy * s) / rx, (dy * c - dx * s) / ry; r = math.hypot(u, v)
            if r <= 1: put(x, y, ramp(cols, .5 + .5 * (dx / max(rx, ry) * light[0] + dy / max(rx, ry) * light[1]) - .25 * r * r + .12, x, y))
            elif line is not None and (r - 1) * min(rx, ry) < 1.7: put(x, y, line)
def limb(points, widths, cols):
    """A jointed leg: thick lines, outlined first and then filled."""
    for grow, fill in ((1.7, False), (0, True)):
        for (x0, y0), (x1, y1), w0, w1 in zip(points, points[1:], widths, widths[1:]):
            n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
            for i in range(n + 1):
                t = i / n; cx, cy, w = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w0 + (w1 - w0) * t + grow
                for y in range(int(cy - w), int(cy + w) + 2):
                    for x in range(int(cx - w), int(cx + w) + 2):
                        dx, dy = (x - cx) * 4 / 3, y - cy
                        if math.hypot(dx, dy) <= w: put(x, y, ramp(cols, .55 - .5 * dy / w, x, y) if fill else 12)

# --- the logo: strokes on a 4 x 6 grid ---------------------------------------------------------
STROKES = {"K": [[(0,0),(0,6)], [(4,0),(.3,3.3)], [(1.4,2.6),(4,6)]], "R": [[(0,6),(0,0),(2.6,0),(3.8,.8),(3.8,2.3),(2.6,3.1),(0,3.1)], [(2,3.1),(4,6)]],
           "A": [[(0,6),(2,0),(4,6)], [(.9,4.1),(3.1,4.1)]], "B": [[(0,0),(2.5,0),(3.6,.8),(3.6,2),(2.5,2.9),(0,2.9)], [(2.5,2.9),(4,3.8),(4,5.1),(2.8,6),(0,6),(0,0)]],
           "E": [[(3.8,0),(0,0),(0,6),(3.8,6)], [(0,3),(3,3)]], "G": [[(4,1),(2.8,0),(1.2,0),(0,1.3),(0,4.7),(1.2,6),(2.8,6),(4,4.8),(4,3.3),(2.4,3.3)]], "N": [[(0,6),(0,0),(4,6),(4,0)]]}
def logo(layer, top, flat=False):
    """flat: lower, on one line, no light, shadow or dithering: packs far better."""
    def near(px, py, a, b):
        ax, ay, bx, by = a[0], a[1], b[0], b[1]; l = (bx - ax) ** 2 + (by - ay) ** 2
        t = max(0, min(1, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / l)); return math.hypot(px - ax - t * (bx - ax), py - ay - t * (by - ay))
    dist = [[99] * W for _ in range(56)]
    for n, ch in enumerate("KRABBEGANG"):
        ox, oy = (12 + n * 24, 9) if flat else (13 + n * 24.2, 10 + (3 if n % 2 else 0)); sx, sy = 3.55, (4.4 if flat else 5.2)         # one grid step in pixels
        for y in range(56):
            for x in range(max(0, int(ox) - 8), min(W, int(ox) + 24)):
                d = min(near(x * 4 / 3, y, (ox * 4 / 3 + a[0] * sx * 4 / 3, oy + a[1] * sy), (ox * 4 / 3 + b[0] * sx * 4 / 3, oy + b[1] * sy)) for s in STROKES[ch] for a, b in zip(s, s[1:]))
                dist[y][x] = min(dist[y][x], d)
    at = lambda x, y: dist[y][x] if 0 <= x < W and 0 <= y < 56 else 99
    for y in range(min(56, len(layer))):
        for x in range(W):
            d = at(x, y)
            if d <= 3.6:
                edge = at(x, y - 2) > 3.6 or at(x - 1, y - 1) > 3.6                # lit from above
                layer[top + y][x] = 13 if edge and (not flat or at(x, y - 1) > 3.6) else (8 if y < 18 else 3 if y < 24 else 4 if y < 33 else 10) if flat else ramp((9, 8, 8, 3, 4, 4, 10), (y - 6) / 42, x, y)
            elif d <= 5.6 or not flat and at(x - 1, y - 3) <= 4.6: layer[top + y][x] = 12

def pack(px, part=0):
    data = bytes(r[i] | r[i + 1] << 4 for r in px for i in range(0, W, 2)); n = len(data); last = {}; out = bytearray(); lit = bytearray(); i = 0
    def best(i):
        top = (0, 0)
        if i + 3 > n: return top
        for j in sorted({i - o for o in (1, 2, 4, 128, 256, 384, 512, 129, 127, 1024)} | set(last.get(data[i:i + 3], ())[-48:]), reverse=True):
            if j < 0 or data[j:j + 3] != data[i:i + 3]: continue
            l = 3
            while l < 130 and i + l < n and data[j + l] == data[i + l]: l += 1
            if l > top[0]: top = (l, i - j)
        return top
    def room(k):                    # end this part if k more bytes and the end do not fit in it
        if part and len(out) % part + k + 1 > part: out.append(0); out.extend(bytes(-len(out) % part))
    def flush():
        while lit:
            room(2); q = bytes(lit[:min(127, part - len(out) % part - 2 if part else 127)]); del lit[:len(q)]; out.append(len(q)); out.extend(q)
    def seen(a, b):
        for k in range(a, b): last.setdefault(data[k:k + 3], []).append(k)
    while i < n:
        l, back = best(i)
        if l >= 4 or l == 3 and not lit:
            if best(i + 1)[0] > l + 1: l = 0          # better to wait a byte
        else: l = 0
        if l: flush(); room(3); out.extend((l + 125, back & 255, back >> 8)); seen(i, i + l); i += l
        else: lit.append(data[i]); seen(i, i + 1); i += 1
    flush(); out.append(0)
    # check it
    back, k = bytearray(), 0
    while k < len(out):
        c = out[k]
        if not c: k = (k // part + 1) * part if part else len(out); continue
        if c < 128: back += out[k + 1:k + 1 + c]; k += 1 + c
        else:
            o = out[k + 1] | out[k + 2] << 8; k += 3
            for _ in range(c - 125): back.append(back[-o])
    if back != data: raise SystemExit("make-title: the packed picture does not unpack")
    return bytes(out)

# --- the picture: sunset, the sea, and a hermit crab on the way home -------------------------------
SEA, SHORE = 128, 168
dice = random.Random(1)
for y in range(SEA):
    for x in range(W): pic[y][x] = ramp((0, 0, 10, 10, 4, 7, 8), (y - 34) / (SEA - 34), x, y)
for i, (x, y) in enumerate([(12,70),(38,66),(70,72),(121,64),(160,69),(203,64),(236,72),(247,62),(92,62),(181,75)]): put(x, y, 13 if i % 3 else 9)
SUN = 74
for y in range(SEA - 30, SEA):
    for x in range(SUN - 26, SUN + 27):
        if math.hypot((x - SUN) * 4 / 3, y - SEA) < 30: pic[y][x] = 8 if y < SEA - 12 or y % 4 else 7
for cx, cy, l in ((176, 92, 34), (196, 97, 26), (28, 104, 22), (128, 108, 16), (222, 112, 20)):       # clouds
    for y in range(-3, 4):
        for x in range(-l, l + 1):
            if abs(x) / l + abs(y) / 4 < .9 + .1 * math.sin(x * .7): put(cx + x, cy + y, 10 if y > 0 else 4)
for y in range(SEA, SHORE + 12):
    for x in range(W):
        c = ramp((10, 14, 14, 5, 5, 6), (y - SEA) / 46, x, y)
        glow = abs(x - SUN + 5 * math.sin(y * 1.9)) < 7 + (y - SEA) * .35
        if y % 3 == 0 and glow and (x * 7 + y * 3) % 9 < 7: c = 8 if (y - SEA) < 16 else 3
        elif y % 5 == 2 and (x * 3 + y * 11) % 37 < 6: c = 6 if y > SEA + 12 else 4
        pic[y][x] = c
for x in range(W):                                               # the beach, with a bank to the right for the hut
    edge = SHORE + 3 * math.sin(x / 17) + 2 * math.sin(x / 7 + 1) - 26 * max(0, min(1, (x - 176) / 34)) ** 2 * (3 - 2 * max(0, min(1, (x - 176) / 34)))
    for y in range(int(edge), H):
        d = y - edge
        c = 13 if d < 2 else 9 if d < 4 else ramp((3, 3, 3, 15), (y - 186) / 90, x, y)
        speck = dice.random()
        if d > 6 and speck < .006: c = 9 if speck < .003 else 11
        pic[y][x] = c
def ground_at(x): return next(y for y in range(SEA, H) if pic[y][x] == 13 and pic[y + 1][x] in (13, 9))
hx, hy = 212, 150                                                # the hut, windows lit
for j in range(26):
    for i in range(34): put(hx + i, hy - 25 + j, 12 if i % 5 == 0 else 11)
for j in range(13):
    for i in range(-j * 2 - 6, j * 2 + 7): put(hx + 17 + i, hy - 38 + j, (10 if j % 3 == 0 else 4) if abs(i) < j * 2 + 5 else 12)
for j in range(17):
    for i in range(12): put(hx + 11 + i, hy - 16 + j, 12 if i in (0, 11) or j == 0 else 8 if j > 3 else 7)
def small(f, x, y, big=1):
    for j, r in enumerate(frames[f]):
        for i, ch in enumerate(r):
            if ch != ".":
                for a in range(big):
                    for b in range(big): put(x + i * big + a, y - 10 * big + j * big + b, K[ch])
WAY = [(x, ground_at(x + 4) + 9) for x in (200, 187, 173)] + [(158, 184), (30, 199), (44, 201), (58, 203)]
def palm(x, y, h, lean):                                           # a dark palm to the left
    for i in range(h):
        cx = x + lean * (i / h) ** 2
        for k in range(-3, 4):
            if abs(k) < 3.4 - i / h * 1.6: put(int(cx + k), y - i, 12 if i % 6 == 0 or k > 0 else 11)
    tx, ty = x + lean, y - h
    for a, l in ((-2.9, 34), (-2.45, 32), (-1.9, 26), (-1.2, 26), (-.65, 32), (-.2, 34), (.25, 26), (-3.35, 26)):
        for i in range(l * 2):
            t = i / l / 2; fx, fy = tx + math.cos(a) * l * t * .8, ty + math.sin(a) * l * t * .8 + 26 * t * t
            for k in range(int(2 + 7 * math.sin(math.pi * min(1, t + .12)))): put(int(fx), int(fy) + k, 12 if (i + k) % 5 else 5)
palm(16, 196, 90, 14)
for n, (x, y) in enumerate(WAY): small(n % 2, x, y)
# the crab: far legs, body, claws, shell, eyes
RED = (10, 4, 4, 4, 3); cx, cy = 104, 198
for dx, k in ((-34, 0), (-14, 1), (8, 0)): limb([(cx + dx + 14, cy + 14), (cx + dx + 2, cy + 22 + k * 3), (cx + dx - 6, cy + 38)], (4, 3.5, 1.5), RED)
blob(cx + 20, cy + 14, 44, 17, RED)
for dx, k in ((-6, 0), (16, 1), (36, 0)): limb([(cx + dx + 6, cy + 18), (cx + dx + 15, cy + 26 + k * 2), (cx + dx + 17, cy + 44)], (5, 4, 1.5), RED)
limb([(cx + 42, cy + 14), (cx + 58, cy + 22), (cx + 70, cy + 14)], (6, 6, 5.5), RED)             # the near claw, open
blob(cx + 76, cy + 4, 13, 12, RED, -.8)
limb([(cx + 71, cy - 2), (cx + 71, cy - 14), (cx + 79, cy - 23)], (6.5, 5.5, 1), RED); limb([(cx + 82, cy + 1), (cx + 90, cy - 7), (cx + 89, cy - 17)], (5.5, 4, 1), RED)
blob(cx + 77, cy + 5, 9, 9, RED, -.8, None)
limb([(cx + 42, cy + 4), (cx + 47, cy - 14)], (3, 2.5), RED); limb([(cx + 52, cy + 6), (cx + 60, cy - 10)], (3, 2.5), RED)
for ex, ey in ((cx + 47, cy - 19), (cx + 61, cy - 15)):
    blob(ex, ey, 7, 7.5, (6, 13, 13, 13)); blob(ex + 1.6, ey + .5, 3, 4, (12, 12), line=None); put(int(ex + 1), int(ey - 2), 13)
sx, sy, R = cx, cy - 12, 47                                         # the shell: a spiral that opens downwards
for y in range(sy - 56, sy + 56):
    for x in range(sx - 46, sx + 47):
        dx, dy = (x - sx) * 4 / 3, y - sy; r = math.hypot(dx, dy); a = math.atan2(dy, dx) / (2 * math.pi)
        if r > R + 1.8: continue
        if r > R: pic[y][x] = 12; continue
        turn = math.log(max(r, 1.2) / R) / math.log(1.95) - a; f = turn % 1                    # 0-1 across a whorl
        lit = .5 - .4 * (dx * .5 + dy * .8) / R + .35 * math.sin(math.pi * f) - .3 * (r / R) ** 4
        band = .42 < f < .8
        if f < .07 or f > .97: c = 12 if r > 5 else 10
        else: c = ramp((12, 10, 10, 10, 4), lit, x, y) if band else ramp((11, 3, 9, 9, 13), lit, x, y)
        pic[y][x] = c
logo(pic, 2)
# who made it: letters of its own, 7 x 11, two pixels thick
CAPS = dict(A="..###.. .#####. ##...## ##...## ##...## ##...## ####### ####### ##...## ##...## ##...##", R="######. ####### ##...## ##...## ##...## ####### ######. ##.##.. ##..##. ##...## ##...##",
            C=".#####. ####### ##...## ##..... ##..... ##..... ##..... ##..... ##...## ####### .#####.", T="######## ######## ...##... ...##... ...##... ...##... ...##... ...##... ...##... ...##... ...##...",
            I="## ## ## ## ## ## ## ## ## ## ##", E="####### ####### ##..... ##..... #####.. #####.. ##..... ##..... ##..... ####### #######", O=".#####. ####### ##...## ##...## ##...## ##...## ##...## ##...## ##...## ####### .#####.",
            **{"2": ".#####. ####### ##...## .....## ....##. ...##.. ..##... .##.... ##..... ####### #######", "0": ".#####. ####### ##...## ##...## ##...## ##...## ##...## ##...## ##...## ####### .#####.", "6": "..####. .#####. ##..... ##..... ######. ####### ##...## ##...## ##...## ####### .#####."})
def maker(text, top):
    glyphs = [CAPS[c].split() if c != " " else ["......"] for c in text]; wide = sum(len(g[0]) + 2 for g in glyphs) - 2; x = (W - wide) // 2; dots = set()
    for y in range(top - 5, top + 16):                          # no stars beside the letters
        for i in range(W):
            if pic[y][i] in (9, 13): pic[y][i] = 10
    for g in glyphs:
        dots |= {(x + i, top + j) for j, r in enumerate(g) for i, ch in enumerate(r) if ch == "#"}; x += len(g[0]) + 2
    x = (W - wide) // 2
    for i in range(24):                                         # a line to each side that thins out
        if i < 12 or i % 2 == 0 and i < 18 or i % 3 == 0:
            for q in (x - 9 - i, x + wide + 8 + i): put(q, top + 5, 9); put(q, top + 6, 0)
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1), (1, 2), (2, 2), (2, 1)):
        for i, j in dots: put(i + dx, j + dy, 0)
    for i, j in dots: put(i, j, 13 if j < top + 4 else ramp((13, 9, 8), (j - top - 3) / 7, i, j))
maker("ARCTIC RETRO 2026", 65)
rom = open(os.path.join(ROOT, "build", "data", "font.bin"), "rb").read()
def words(s, y, c):
    x0 = (W - len(s) * 8) // 2
    for ink, ox, oy in ((12, 1, 1), (12, 1, 0), (12, 0, 1), (12, -1, 0), (12, 0, -1), (c, 0, 0)):
        for n, ch in enumerate(s):
            for j in range(8):
                for i in range(8):
                    if rom[(ord(ch) - 32) * 8 + j] >> (7 - i) & 1: put(x0 + n * 8 + i + ox, y + j + oy, ink)
words("TRYKK MELLOMROM", 244, 13)

small_logo = [[12] * W for _ in range(48)]; logo(small_logo, 0, True)

# --- the beach at night: the crabs walk from the cave to the hut ------------------------------
# On black, like the pages above it. They walk in lines BEACH_FEET - 9 to BEACH_FEET.
BEACH_H, BEACH_FEET = 48, 38
sky, pic = pic, [[12] * W for _ in range(BEACH_H)]
MX, MY, MR, HORIZON = 176, 13, 11, 24
for y in range(HORIZON):                                         # the moon
    for x in range(W):
        r = math.hypot((x - MX) * 4 / 3, y - MY)
        if r < MR:
            c = 13 if (x - MX) * 4 / 3 * -.6 + (y - MY) * -.6 > -3 else 9
            for ax, ay, ar in ((-3, -3, 2.6), (3, 2, 3.2), (-2, 5, 1.8), (4, -5, 1.6)):
                if math.hypot((x - MX - ax) * 4 / 3, y - MY - ay) < ar: c = 9 if c == 13 else 3
            pic[y][x] = c
for y in range(HORIZON, 37):                                     # the sea, brighter towards the beach
    for x in range(0, W, 4):
        glow = abs(x + 2 - MX) < 5 + (y - HORIZON) * 1.6 and (x // 4 + y * 3) % 3
        c = 6 if y == HORIZON else 14 if y < 28 else 5
        for k in range(4): pic[y][x + k] = c
        if glow and y % 2: pic[y][x] = pic[y][x + 1] = pic[y][x + 2] = 13 if y < 29 else 9
        elif (x * 5 + y * 28) % 64 == 0: pic[y][x] = pic[y][x + 1] = 6
for x in range(W):                                               # sand, dark further down
    top = 33 + round(1.4 * math.sin(x / 19) + .8 * math.sin(x / 8))
    for y in range(top, BEACH_H):
        pic[y][x] = 13 if y == top else 3 if y < 41 else (3 if (x + y) % 2 else 11) if y < 42 else 11 if y < 44 else (11 if (x + y) % 2 else 12) if y < 46 else 12
def rock(cx, base, w, h):
    for y in range(base - h, base + 1):
        for x in range(cx - w, cx + w + 1):
            t = (base - y) / h; edge = w * math.sqrt(max(0, 1 - t * t)) + 1.5 * math.sin(y * 1.7)
            if abs(x - cx) <= edge: put(x, y, 2 if x - cx < -edge * .1 - 2 + 3 * math.sin(y * .9) or y < base - h + 3 else 1)
def tree(x, y, h, lean):
    for i in range(h):
        cx = int(x + lean * (i / h) ** 2)
        for k in range(3): put(cx + k, y - i, 1 if i % 4 == 0 else 11 if k else 3)
    tx, ty = x + lean + 1, y - h
    for a, l in ((-3.0, 17), (-2.4, 15), (-1.6, 10), (-.75, 15), (-.15, 17), (.5, 11), (-3.7, 11)):
        for i in range(l * 2):
            t = i / l / 2; fx, fy = tx + math.cos(a) * l * t * .85, ty + math.sin(a) * l * t * .7 + 11 * t * t
            for k in range(3 if t < .75 else 2): put(int(fx), int(fy) + k, 6 if k == 0 else 5)
tree(38, 36, 25, -8)
rock(15, 38, 17, 15)
for y in range(28, 39):                                          # the way out of the cave
    for x in range(17, 30):
        if (x - 23) ** 2 / 30 + (min(y, 33) - 33) ** 2 / 26 <= 1: put(x, y, 12)
hx, base = 214, 38                                               # the hut, with light in the door
for j in range(15):
    for i in range(30): put(hx + i, base - 14 + j, 1 if i % 5 == 0 else 11)
for j in range(10):
    for i in range(-j * 2 + 0 - 1, j * 2 + 2): put(hx + 15 + i, base - 24 + j, 10 if j % 3 == 2 or abs(i) >= j * 2 else 4)
for j in range(12):
    for i in range(10): put(hx + 10 + i, base - 11 + j, 1 if i in (0, 9) or j == 0 else 8)
beach, pic = pic, sky

D = os.path.join(ROOT, "build", "data")
title, strip, shore = pack(pic, 2048), pack(small_logo), pack(beach)
if len(strip) > 0x700: raise SystemExit(f"make-title: the logo takes {len(strip)} bytes, and there is room for 1792")
open(os.path.join(D, "title.bin"), "wb").write(bytes(c for r in pic for c in r))      # for the tests
open(os.path.join(D, "beachpic.bin"), "wb").write(bytes(c for r in beach for c in r))
open(os.path.join(D, "TITTEL.DAT"), "wb").write(title.ljust(-(-len(title) // 2048) * 2048, b"\0")); open(os.path.join(D, "logo.bin"), "wb").write(strip)
open(os.path.join(D, "beach.bin"), "wb").write(shore)
if __name__ == "__main__":
    from sheet import BASE, rgb
    for name, p in (("title", pic), ("logo", small_logo), ("beach", beach)):
        im = Image.new("RGB", (W, len(p))); im.putdata([rgb(BASE[c]) for r in p for c in r]); im.resize((1024, len(p) * 3), 0).save(os.path.join(ROOT, "build", name + ".png"))
    print(f"make-title: picture {len(title)} bytes, logo {len(strip)}, beach {len(shore)}")
