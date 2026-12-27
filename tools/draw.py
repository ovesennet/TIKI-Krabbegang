"""draw.py - draws a level: ground and decoration as pictures, cut into tiles.

  use(set)  fresh()  slab / block / hatch / hut / plant / trap ...  sky()  level(...)

Used by levels.py (the levels) and make-data.py (which writes the files).
"""
from art_tiles import C, SETS, steel
W, H = 256, 512
SOLID, STEEL, ONLY_L, ONLY_R, WATER, TRAP = 1, 2, 4, 8, 16, 32
def fresh():
    """Start a new level picture."""
    global ground, deco, cflag
    ground, deco = ([[0] * W for _ in range(H)] for _ in range(2)); cflag = {}

EDGE = [0,0,1,1,2,2,1,1,0,0,0,1,2,3,2,1]
def block(cx0, cx1, cy0, cy1, tex, flag):
    """Whole cells of one material: ground, or a pool in the decoration."""
    for cy in range(cy0, cy1):
        for cx in range(cx0, cx1):
            cflag[cx, cy] = flag
            for y in range(cy * 8, cy * 8 + 8):
                for x in range(cx * 8, cx * 8 + 8):
                    if flag == WATER: ground[y][x], deco[y][x] = 0, tex(x, y - cy0 * 8)
                    else: ground[y][x] = tex(x, y)
class Now:
    """The set in use: its materials (kit.soft, kit.hard, kit.pool ...)."""
    def __getattr__(s, name): return getattr(SETS[tileset], name)
kit = Now()
def slab(x0, x1, y0, y1, material):
    """Ground from x0 to x1, top at y0 (a multiple of 8), ragged underside."""
    tex, crust, under = material
    for x in range(x0, x1):
        cut = 0
        if x0 > 0: cut = max(cut, 4 - (x - x0))
        if x1 < W: cut = max(cut, 4 - (x1 - 1 - x))
        top, bot = y0 + cut // 2, y1 - EDGE[x % 16] - cut * 2
        for y in range(top, min(bot, H)):
            ground[y][x] = under if y >= bot - 2 else crust(x, y - top) or tex(x, y - y0)
def art(layer, x, y, rows, key):
    for j, r in enumerate(rows):
        for i, ch in enumerate(r):
            if ch != '.': layer[y + j][x + i] = key[ch]
def plant(x, y, kind):
    """One of the set's four plants, on the ground at line y."""
    art(deco, x, y - 8, kit.plants[kind], C)
def ceiling(*hangs):
    """The cave's roof, and what hangs from it at these cells (odd ones)."""
    for x in range(W):
        for y in range(10 + EDGE[(x + 5) % 16] * 2): ground[y][x] = kit.hard[0](x, y) if y < 8 + EDGE[(x + 5) % 16] * 2 else kit.hard[2]
    for cx in hangs: art(deco, cx * 8, 16, kit.hang, C)
def hatch(cx=5, cy=1):
    """A clam (or what the place has), 4 x 3 cells from cell cx, cy; in the ceiling
    if cy = 1. Returns where the crabs come out."""
    a, b = kit.hatch; X, Y = cx * 8 - 40, cy * 8 - 8
    for y in range(8 + Y, 32 + Y):
        for x in range(40 + X, 72 + X): ground[y][x] = 0
    for j in range(13):
        w = 15 - abs(j - 4)
        for i in range(-w, w + 1): deco[Y + 10 + j][X + 56 + i] = 12 if abs(i) == w else (a if (i + 40) % 6 < 4 else b)
    for j in range(6):
        for i in (-1, 1):
            for k in range(3): deco[Y + 23 + j][X + 56 + i * (10 + j // 2) + k - 1] = a if j % 3 else b
    return (cx * 8 + 12) // 2, Y + 34
def hut(HX, HY, lamp=True):
    """Plank walls, a roof, a lit door and a lantern. Stands on line HY; HX is a multiple of 8."""
    (wall, gap), (ra, rb) = kit.wall, kit.roof
    def box(x, y, w, h, c):
        for j in range(h):
            for i in range(min(w, W - x)): deco[y + j][x + i] = c
    box(HX, HY - 20, 28, 20, wall)
    for i in range(0, 28, 4): box(HX + i, HY - 20, 1, 20, gap)
    for j in range(9): box(max(0, HX + 11 - j * 2), HY - 28 + j, 6 + j * 4 - max(0, j * 2 - 11 - HX), 1, ra if j % 3 else rb)
    box(HX + 9, HY - 13, 11, 13, 12); box(HX + 10, HY - 14, 9, 1, 12)
    box(HX + 11, HY - 9, 7, 9, 3); box(HX + 12, HY - 6, 5, 6, 8)
    if lamp:
        box(HX + 40, HY - 20, 1, 20, wall); box(HX + 36, HY - 20, 5, 1, wall)
        box(HX + 34, HY - 19, 5, 5, 8); box(HX + 35, HY - 18, 3, 3, 13)
    return (HX + 11) // 2, HY - 1
def sky():
    """What is far away, wherever there is room for it. Call it last."""
    for w, rows, places in kit.sky:
        for cx, cy in places:
            area = [(x, y) for y in range(cy * 8, cy * 8 + len(rows)) for x in range(cx * 8, cx * 8 + w * 8)]
            if not any(ground[y][x] or deco[y][x] for x, y in area): art(deco, cx * 8, cy * 8, rows, C)
def trap(cx, cy):
    art(deco, cx * 8, cy * 8, kit.open, C)
    for i in range(4): cflag[cx + i % 2, cy + i // 2] = TRAP
    return cx, cy

# --- tiles: a set may be shared by several levels ------------------------------------------------------
sets = {}
def use(n):
    """The levels that follow take their tiles from set n."""
    global tiles, flags, index, tileset
    tileset = n; tiles, flags, index = sets.setdefault(n, ([], [], {})); add_tile(tuple((0,) * 8 for _ in range(8)), 0)
def add_tile(p, flag):
    if (p, flag) not in index:
        index[p, flag] = len(tiles); tiles.append(p); flags.append(flag)
    return index[p, flag]
def cut():
    cells = []
    for cy in range(H // 8):
        for cx in range(W // 8):
            g, d = ([[layer[cy * 8 + j][cx * 8 + i] for i in range(8)] for j in range(8)] for layer in (ground, deco))
            solid = any(map(any, g)); f = cflag.get((cx, cy), 0)
            p = tuple(tuple(r) for r in (g if solid else d))
            cells.append(add_tile(p, (f | SOLID) if solid else f))
    return bytes(cells)
SHUT_TILES = lambda: [add_tile(tuple(tuple(C.get(c, 0) for c in kit.shut[y + j][x:x + 8]) for j in range(8)), TRAP)
                      for y in (0, 8) for x in (0, 8)]
NO = dict(zip("ÆØÅ", "[\\]"))
def word(v): return bytes((v & 255, v >> 8))
levels = []
def level(name, crabs, save, time, rate, door, skills, hatch=(26, 34), traps=()):
    cells = cut()
    head = "".join(NO.get(c, c) for c in name).encode("ascii").ljust(24, b"\0")
    head += bytes((crabs, save)) + word(time) + bytes((rate, hatch[0])) + word(hatch[1]) + bytes((door[0],)) + word(door[1])
    head = (head + bytes((tileset,))).ljust(40, b"\0") + bytes(skills) + bytes((len(traps),))
    for cx, cy in traps:            # place, open tiles, shut tiles
        head += bytes((cx, cy)) + bytes(cells[(cy + i // 2) * 32 + cx + i % 2] for i in range(4)) + bytes(SHUT_TILES())
    if len(head) > 128: raise SystemExit("too many traps in " + name)
    if len(name) > 22: raise SystemExit("too long a name: " + name)
    levels.append(head.ljust(128, b"\0") + cells)

