"""levels.py - the game's levels, and a solution to each.

A level is a function that draws it (draw.py) and returns the door; @lev gives its
numbers. SOLVE holds what a player does: do(skill, x, floor, direction) is "the
first crab that walks past x on that floor gets the skill", in the order written.
x is a pixel, floor the line of the ground's top (or near it); by: so far to the left
of the crab that stands with Stoppe; nth: not the first to get there but the nth;
also: need not wait, the next in the list may come first. tools/try.py plays them, and
tests/levels/run.py proves them in the real program.
"""
import draw
from draw import *
CLIMB, GLIDE, POP, STOP, BUILD, BORE, MINE, DIG = range(8)
L, R = -1, 1
LEVELS, SOLVE = [], {}
def lev(name, tiles, crabs, save, seconds, rate, tempo=None, **skills):
    """The skills: klatre, sveve, smelle, stoppe, bygge, bore, hakke, grave. tempo:
    what the solution raises the rate to."""
    order = "klatre sveve smelle stoppe bygge bore hakke grave".split()
    assert not set(skills) - set(order), skills
    def add(f):
        LEVELS.append((name, tiles, crabs, save, seconds, rate, [skills.get(k, 0) for k in order], f, tempo)); return f
    return add
def do(skill, x=None, floor=None, d=0, n=None, state=1, after=0, at=None, near=3, by=None, nth=1, also=False):
    return dict(nth=nth, also=also, at=at, near=near, by=by, skill=skill, x=x, floor=floor, d=d, n=n, state=state, after=after)
def solve(*steps): SOLVE[len(LEVELS)] = list(steps)
def make():
    for name, tiles, crabs, save, seconds, rate, skills, f, tempo in LEVELS:
        use(tiles); fresh(); traps.clear(); out[0] = (26, 34)
        door = f(); sky()
        level(name, crabs, save, seconds, rate, door, skills, hatch=out[0], traps=traps)
traps, out = [], [None]
def open_hatch(cx=5, cy=1): out[0] = hatch(cx, cy)
def catch(cx, cy): traps.append(trap(cx, cy))
def soft(x0, x1, y0, y1): slab(x0, x1, y0, y1, kit.soft)
def patch(x0, x1, y0, y1):
    """Soft ground set into something else, whole cells of it."""
    for y in range(y0, y1):
        for x in range(x0, x1): draw.ground[y][x] = 0; draw.cflag.pop((x // 8, y // 8), None)
    tex, crust, under = kit.soft
    for y in range(y0, y1):
        for x in range(x0, x1): draw.ground[y][x] = crust(x, y - y0) or tex(x, y - y0)
def hard(x0, x1, y0, y1): slab(x0, x1, y0, y1, kit.hard)
def cells(x0, x1, y0, y1, tex, flag): block(x0 // 8, x1 // 8, y0 // 8, y1 // 8, tex, flag)
def metal(*box): cells(*box, steel, STEEL)
def pool(*box): cells(*box, kit.pool, WATER)
def go_left(*box): cells(*box, kit.left, ONLY_L)        # may only be dug going left
def go_right(*box): cells(*box, kit.right, ONLY_R)
def plug(*box): cells(*box, kit.hard[0], 0)              # rock cut to size
def plants(*all):
    for x, y, k in all: plant(x, y, k)

# === LAVVANN =============================================================================
@lev("RETT NED", 1, 10, 50, 300, 50, grave=10)
def first():
    """Nobody can die, and digging anywhere leads home. No hole may be deeper than 64
    lines, wherever they dig: the steel cell keeps them from digging under the hatch,
    and the ground at the bottom is steel, too."""
    ceiling(3, 13, 21, 29)
    soft(0, 256, 88, 104); metal(56, 64, 88, 104); soft(0, 184, 120, 136)
    hard(0, 256, 152, 520); metal(0, 256, 152, 160)
    plants((8,88,0),(144,88,1),(232,88,2),(24,120,3),(136,120,0),(88,152,2),(184,152,1),(40,152,1),(120,152,3))
    open_hatch(); return hut(216, 152, False)
solve(do(DIG, 100, 88), do(DIG, None, 120, n=0))

@lev("TRAPPA", 3, 12, 50, 300, 50, bygge=10, grave=10)
def _():
    """As safe. Dig down, and build up to the hut."""
    ceiling(3, 13, 21, 29)
    soft(0, 256, 80, 96); metal(56, 64, 80, 96)
    hard(176, 256, 128, 520)                             # 16 lines up: too high to climb
    hard(0, 176, 144, 520); metal(0, 176, 144, 152); metal(176, 256, 128, 136)
    plants((8,80,0),(144,80,1),(224,80,2),(24,144,0),(120,144,3),(72,144,1))
    open_hatch(); return hut(208, 128, False)
solve(do(DIG, 80, 80), do(BUILD, 132, 144, R))

@lev("LANG VEI NED", 2, 12, 50, 300, 35, sveve=12)
def _():
    """The way down is far too deep without a sail. One for each crab."""
    ceiling(1, 13, 21, 29)
    soft(0, 176, 64, 88); hard(0, 256, 200, 520)
    plants((8,64,0),(112,64,1),(150,64,2),(96,200,3),(144,200,1),(232,200,0),(8,200,2))
    open_hatch(); return hut(40, 200, False)
solve(*[do(GLIDE, n=i) for i in range(8)])

@lev("HIT, MEN IKKE LENGER", 1, 20, 40, 300, 40, stoppe=5)
def _():
    """To the right they fall in the water, to the left there is a ledge."""
    ceiling(3, 13, 21, 29)
    soft(24, 224, 96, 120); hard(0, 56, 152, 520); hard(48, 256, 208, 520); pool(56, 256, 192, 208)
    plants((104,96,0),(176,96,2),(40,152,1))
    open_hatch(); return hut(8, 152, False)
solve(do(STOP, 200, 96, R))

@lev("GJENNOM VEGGEN", 4, 20, 50, 300, 45, bore=10)
def _():
    """Two walls to bore through, and an edge behind them."""
    ceiling(1, 13, 21, 29)
    hard(24, 256, 96, 520); hard(0, 256, 208, 520); pool(0, 24, 192, 208)
    for y in range(96, 144):
        for x in range(152, 256): draw.ground[y][x] = 0
    hard(144, 256, 144, 520)
    soft(112, 144, 32, 112); soft(184, 208, 72, 160)
    plants((32,96,0),(80,96,2),(156,144,1),(168,144,3))
    open_hatch(); return hut(216, 144, False)
solve(do(BORE, 100, 96, R), do(BORE, 172, 144, R))

@lev("PÅ SKRÅ", 2, 20, 60, 300, 45, hakke=5)
def _():
    """Down through the hill to the cave in its side."""
    ceiling(1, 13, 21, 29)
    hard(0, 144, 80, 520); hard(136, 256, 184, 520); soft(0, 256, 72, 136)
    plants((8,72,0),(120,72,1),(200,72,2),(240,72,0),(160,184,3),(184,184,1))
    open_hatch(); return hut(216, 184, False)
solve(do(MINE, 80, 72, R))

@lev("BRATT", 3, 10, 50, 300, 35, klatre=10, sveve=10)
def _():
    """Up the wall, and a long way down on the other side."""
    ceiling(3, 13, 21, 29)
    hard(0, 120, 96, 520); hard(112, 144, 40, 520); hard(136, 256, 200, 520)
    plants((8,96,0),(32,96,2),(88,96,3),(152,200,1),(168,200,2),(240,200,0))
    open_hatch(); return hut(200, 200, False)
solve(*[do(k, n=i) for i in range(6) for k in (CLIMB, GLIDE)])

@lev("ET LITE SMELL", 4, 20, 50, 300, 45, smelle=5, stoppe=5)
def _():
    """The rock is thin: all along the first floor, but only in the middle of the next."""
    ceiling(1, 13, 21, 29)
    plug(0, 256, 80, 88)
    metal(0, 104, 136, 152); metal(152, 256, 136, 152); plug(104, 152, 136, 144)
    hard(0, 256, 192, 520)
    plants((8,80,1),(120,80,2),(216,80,3),(24,136,1),(208,136,0),(72,192,2),(144,192,1),(120,136,3))
    open_hatch(); return hut(200, 192, False)
solve(do(POP, 80, 80), do(STOP, 124, 136), do(POP, state=3))

@lev("HARDT FJELL", 1, 30, 60, 300, 50, bore=8, grave=8)
def _():
    """Steel cannot be dug. The way down is at the ends."""
    ceiling(3, 13, 21, 29)
    metal(0, 200, 72, 88); soft(200, 256, 72, 88)
    soft(0, 56, 128, 144); metal(56, 256, 128, 144)
    hard(0, 256, 184, 520); soft(136, 168, 144, 200)
    plants((16,72,0),(120,72,1),(224,72,2),(16,128,3),(144,128,0),(232,128,1),(64,184,2),(104,184,1),(184,184,3))
    open_hatch(); return hut(208, 184, False)
solve(do(DIG, 216, 72), do(DIG, 44, 128, L), do(BORE, 124, 184, R))

@lev("ALT PÅ EN GANG", 2, 20, 50, 360, 50, klatre=3, sveve=10, smelle=4, stoppe=3, bygge=6, bore=4, hakke=4, grave=3)
def _():
    """Every skill has something to do, on the way down through a tall cave."""
    ceiling(1, 11, 17, 25)
    soft(0, 256, 80, 104)
    metal(0, 216, 96, 104)                               # no way down but at the far right
    go_left(144, 168, 40, 80)                            # over it, and dig back
    hard(56, 256, 152, 176); soft(96, 256, 232, 256); hard(0, 64, 224, 304); hard(104, 256, 256, 304)
    pool(64, 104, 264, 296); hard(0, 256, 296, 328); soft(40, 200, 392, 416); hard(0, 256, 488, 520)
    catch(17, 17)
    plants((8,80,0),(192,80,1),(72,152,3),(224,152,2),(200,232,0),(80,392,3),(144,392,2),(24,488,0),(160,488,1))
    open_hatch(); return hut(8, 224, False)
solve(do(CLIMB, n=0), do(BORE, 174, 80, L, n=0), do(MINE, 202, 80, R), do(MINE, 216, 152, L), do(BUILD, 108, 232, L), do(STOP, 124, 232, L),
      do(POP, state=3, after=40))

# === FLO =================================================================================
@lev("BROEN HJEM", 1, 40, 50, 300, 40, smelle=5, stoppe=5, bygge=10)
def gap():
    """Hold them back while one builds, then blow the way open."""
    ceiling(3, 13, 21, 29)
    soft(0, 136, 88, 112); hard(176, 256, 88, 520); hard(0, 184, 208, 520); pool(0, 176, 192, 208)
    plants((8,88,0),(32,88,2),(112,88,1),(192,88,3))
    open_hatch(); return hut(216, 88, False)
solve(do(BUILD, 122, 88, R), do(STOP, 80, 88, R), do(POP, state=3, after=50))

@lev("RUNDT KLUMPEN", 2, 40, 60, 300, 45, bore=5, hakke=10, grave=5)
def _():
    """The cave is right below, but so is a lump of steel. A straight shaft is too deep."""
    ceiling(1, 13, 21, 29)
    hard(0, 160, 80, 520); hard(152, 256, 80, 216); hard(152, 256, 248, 520); soft(0, 256, 72, 104)
    metal(80, 152, 128, 160)
    plants((8,72,0),(120,72,1),(200,72,2),(240,72,0),(168,248,3),(232,248,1))
    open_hatch(); return hut(192, 248, False)
solve(do(MINE, 120, 72, R), do(DIG, 246, 200, L, near=14))

@lev("TAKHØYDE", 4, 40, 70, 300, 45, klatre=3, bore=5)
def _():
    """The arrows only let them through from the other side: one has to climb over, and
    turns back under the roof."""
    ceiling(1, 11, 17, 21)
    hard(0, 256, 96, 520); go_left(120, 136, 48, 96); soft(200, 216, 0, 112); hard(152, 208, 0, 48)
    plants((8,96,0),(80,96,1),(152,96,2),(176,96,3))
    open_hatch(); return hut(224, 96, False)
solve(do(CLIMB, n=0), do(BORE, 142, 96, L, n=0), do(BORE, 188, 96, R))

@lev("BLOMSTER SOM BITER", 2, 50, 60, 300, 40, smelle=4, stoppe=4, bygge=10)
def _():
    """A flower takes one, and then rests a while. Go over it."""
    ceiling(1, 13, 21, 29)
    hard(0, 256, 96, 520); catch(16, 10); catch(23, 10)
    plants((8,96,0),(88,96,1),(168,96,2))
    open_hatch(); return hut(216, 96, False)
solve(do(BUILD, 96, 96, R), do(BUILD, 152, 96, R))

@lev("OPP TIL LYSET", 3, 40, 50, 360, 40, smelle=5, stoppe=5, bygge=15)
def stairs():
    """Five stairs up. The higher they are, the worse it is to fall."""
    ceiling(3, 9, 21, 29)
    hard(0, 256, 440, 520)
    for i, y in enumerate((416, 392, 368, 344, 320)):
        if i % 2: soft(40, 136, y, y + 16); hard(40, 56, y - 24, y + 16)
        else: soft(168, 256, y, y + 16)
    plants((72,440,0),(232,440,2),(200,416,1),(88,392,3),(224,368,1),(96,344,0),(176,320,3))
    open_hatch(0, 45); return hut(208, 320, False)
solve(do(BUILD, 118, 440, R), do(BUILD, 180, 416, L), do(BUILD, 118, 392, R), do(BUILD, 180, 368, L), do(BUILD, 118, 344, R))

@lev("SKYND DERE!", 4, 60, 65, 240, 20, tempo=99)
def _():
    """No skills at all: the trap needs time to open again. Raise the rate."""
    ceiling(1, 13, 21, 29)
    hard(0, 256, 96, 520); catch(18, 10)
    plants((8,96,0),(88,96,1),(184,96,2))
    open_hatch(); return hut(208, 96, False)
solve()

@lev("MYK LANDING", 1, 40, 60, 300, 40, sveve=3, smelle=4, stoppe=4, bygge=8)
def slope():
    """One sails down and builds a slope for the others to land on."""
    ceiling(3, 13, 21, 29)
    soft(0, 160, 96, 120); hard(0, 256, 200, 520)
    plants((8,96,0),(104,96,2),(72,200,1),(112,200,3),(184,200,1))
    open_hatch(); return hut(24, 200, False)
solve(do(GLIDE, n=0), do(STOP, 120, 96, R, n=1), do(BUILD, 248, 200, L, n=0), do(BUILD, n=0, state=6), do(POP, state=3, after=70))

@lev("PILENES VEI", 5, 50, 70, 300, 50, bore=8, grave=6)
def _():
    """Each wall can only be bored the way its arrows point."""
    ceiling(1, 13, 21, 29)
    metal(0, 200, 88, 104); soft(200, 256, 88, 104); soft(0, 56, 144, 160); metal(56, 256, 144, 160); hard(0, 256, 200, 520)
    go_right(128, 144, 24, 88); go_left(128, 144, 104, 144); go_right(128, 144, 160, 200)
    plants((8,88,0),(88,88,1),(168,88,2),(16,144,3),(224,144,0),(80,200,1),(168,200,2))
    open_hatch(); return hut(208, 200, False)
solve(do(BORE, 114, 88, R), do(DIG, 206, 88, R), do(BORE, 150, 144, L), do(DIG, 44, 144, L), do(BORE, 114, 200, R))

@lev("DRIVVED", 3, 40, 60, 300, 40, smelle=4, stoppe=4, bygge=8)
def pond():
    """A wide, deep pool, and a cliff on the other side as high as two bridges."""
    ceiling(15, 21, 25, 29)
    hard(0, 104, 0, 56); hard(0, 88, 136, 520); hard(176, 256, 88, 520); hard(80, 184, 208, 520); pool(88, 176, 192, 208)
    plants((8,136,0),(40,136,1),(192,88,3))
    open_hatch(3, 6); return hut(216, 88, False)
solve(do(BUILD, 76, 136, R), do(STOP, 46, 136, R), do(BUILD, n=0, state=6), do(POP, state=3, after=70))

@lev("DEN STORE FJELLSIDEN", 2, 50, 50, 360, 45, klatre=2, sveve=2, smelle=4, stoppe=4, bygge=6, bore=4, hakke=6, grave=4)
def _():
    """Down a whole mountain, and no fall may be too long."""
    ceiling(1, 13, 21, 29)
    soft(0, 200, 72, 96); soft(0, 120, 152, 176); hard(160, 256, 128, 264); hard(0, 256, 320, 520); soft(96, 128, 264, 336)
    hard(0, 128, 248, 272)
    plants((8,72,0),(112,72,1),(176,72,2),(24,152,3),(88,152,0),(208,128,1),(240,128,0),(160,320,2),(224,320,3),(64,320,1),(16,248,0),(72,248,2))
    open_hatch(); return hut(24, 320, False)
solve(do(MINE, 58, 72, R), do(BUILD, 108, 152, R), do(MINE, 176, 128, R), do(MINE, 246, 200, L, near=14, after=160), do(BORE, 134, 320, L))

# === STORM ===============================================================================
lev("ETT FORSØK", 1, 50, 90, 240, 40, smelle=1, stoppe=1, bygge=1)(gap)
solve(do(BUILD, 122, 88, R), do(STOP, 80, 88, R), do(POP, state=3, after=50))

@lev("LØST FJELL", 4, 60, 96, 240, 45, stoppe=1, hakke=1)
def cliff():
    """Too deep to walk off, but not from the bottom of the rock."""
    ceiling(1, 13, 21, 29)
    soft(0, 176, 88, 136); hard(0, 256, 184, 520)
    plants((8,88,0),(112,88,1),(152,88,2),(24,184,1),(96,184,3),(152,184,0))
    open_hatch(); return hut(208, 184, False)
solve(do(STOP, 160, 88, R), do(MINE, 90, 88, R))

@lev("BRØNNEN", 3, 60, 80, 300, 45, bygge=3, bore=1)
def _():
    """Out of the well: two stairs in one, from the far wall."""
    ceiling(15, 21, 25, 29)
    hard(0, 104, 0, 48); hard(0, 32, 72, 520); hard(136, 256, 80, 520); hard(24, 144, 128, 520); soft(168, 184, 24, 96)
    plants((56,128,0),(112,128,1),(144,80,3),(192,80,2),(8,72,2))
    open_hatch(6, 5); return hut(216, 80, False)
solve(do(BUILD, 38, 128, R), do(BUILD, state=6), do(BORE, 154, 80, R))

@lev("FORBI OG NED", 2, 60, 55, 240, 30, tempo=99, bore=1, grave=1)
def _():
    """Between two flowers the ground is soft."""
    ceiling(1, 13, 21, 29)
    metal(0, 144, 96, 112); soft(144, 184, 96, 112); metal(184, 256, 96, 112); catch(14, 10); catch(24, 10)
    hard(0, 256, 152, 520); soft(96, 112, 112, 168)
    plants((8,96,0),(80,96,1),(160,96,2),(224,96,3),(8,152,1),(136,152,3),(216,152,0))
    open_hatch(); return hut(40, 152, False)
solve(do(DIG, 156, 96, R), do(BORE, 118, 152, L))

@lev("LANGT UNDER", 3, 60, 80, 300, 45, stoppe=1, bygge=2, hakke=1, grave=1)
def _():
    """Down at the left, on through the middle, and back up to the cliff."""
    ceiling(3, 13, 21, 29)
    soft(0, 24, 80, 96); metal(24, 256, 80, 96); metal(0, 72, 136, 152); soft(72, 200, 136, 160)
    hard(0, 256, 216, 520); hard(0, 64, 168, 520)
    plants((8,80,0),(120,80,1),(216,80,2),(96,136,3),(168,136,0),(40,136,1),(88,216,1),(160,216,3),(232,216,2))
    open_hatch(); return hut(16, 168, False)
solve(do(DIG, 14, 80, L), do(STOP, 184, 136, R), do(MINE, 90, 136, R), do(BUILD, 156, 216, L), do(BUILD, state=6))

@lev("KAPPLØP", 4, 50, 90, 60, 40, tempo=99, bygge=2, bore=2)
def _():
    """One minute."""
    ceiling(1, 13, 21, 29)
    hard(0, 200, 96, 520); hard(192, 256, 80, 520); soft(112, 144, 16, 112)
    plants((8,96,0),(80,96,2),(160,96,1),(200,80,3))
    open_hatch(); return hut(216, 80, False)
solve(do(BORE, 98, 96, R), do(BUILD, 160, 96, R))

@lev("SEILEREN", 2, 60, 90, 300, 40, sveve=1, bygge=1, bore=1, grave=2)
def _():
    """One sails down on the right and opens the wall for those who dig down on the left."""
    ceiling(1, 13, 21, 29)
    soft(0, 160, 88, 104); soft(0, 128, 144, 160); hard(0, 256, 200, 520); hard(208, 256, 184, 520)
    go_left(128, 144, 104, 200)
    plants((8,88,0),(104,88,1),(24,144,2),(88,144,3),(16,200,1),(72,200,0),(176,200,3))
    open_hatch(); return hut(216, 184, False)
solve(do(GLIDE, n=0), do(DIG, 60, 88, R, n=1), do(DIG, 90, 144, R), do(BORE, 150, 200, L, n=0), do(BUILD, 172, 200, R))

@lev("HALVVEIS", 1, 60, 95, 240, 45, bore=1, grave=1)
def _():
    """A hole through the ledge is too deep, but half a hole is not."""
    ceiling(3, 13, 21, 29)
    soft(0, 120, 88, 128); hard(0, 256, 176, 520)
    plants((8,88,0),(88,88,2),(24,176,1),(96,176,3),(160,176,1))
    open_hatch(); return hut(208, 176, False)
solve(do(DIG, 70, 88, R), do(BORE, None, 118, state=4))

lev("FEM TRAPPER", 3, 60, 80, 300, 40, bygge=5)(stairs)
solve(do(BUILD, 118, 440, R), do(BUILD, 180, 416, L), do(BUILD, 118, 392, R), do(BUILD, 180, 368, L), do(BUILD, 118, 344, R))

@lev("STORMKAST", 4, 70, 75, 360, 45, smelle=1, stoppe=1, bygge=2, bore=1, hakke=1, grave=1)
def _():
    """Over, down in a zigzag, back through the wall and over the last trap."""
    ceiling(1, 13, 21, 29)
    soft(0, 152, 88, 112); hard(184, 256, 88, 152); hard(184, 200, 80, 104)
    hard(40, 256, 184, 520); hard(0, 48, 224, 520); soft(136, 160, 104, 200); catch(10, 21)
    plants((8,88,0),(32,88,2),(120,88,1),(208,88,3),(200,184,0),(232,184,1),(112,184,2),(56,184,1))
    open_hatch(); return hut(8, 224, False)
solve(do(BUILD, 134, 88, R), do(STOP, 90, 88, R), do(POP, state=3, after=50), do(MINE, 204, 88, R), do(DIG, 246, 134, L, near=10, after=100),
      do(BORE, 166, 184, L), do(BUILD, 122, 184, L))

# === SPRINGFLO ===========================================================================
lev("RETT NED IGJEN", 1, 60, 100, 60, 30, tempo=99, grave=1)(first)
solve(do(DIG, 100, 88, R))

@lev("HUNDRE PROSENT", 5, 50, 100, 240, 45, hakke=1)
def _():
    """The first one must find the gap in the steel: nobody else may reach the edge."""
    ceiling(1, 13, 21, 29)
    soft(0, 176, 88, 136); metal(0, 120, 120, 136); metal(160, 176, 88, 136); hard(0, 256, 184, 520)
    plants((8,88,0),(112,88,1),(144,88,2),(24,184,1),(96,184,3),(152,184,0))
    open_hatch(); return hut(208, 184, False)
solve(do(MINE, 90, 88, R))

@lev("EN AV HVER", 5, 50, 90, 300, 45, klatre=1, sveve=1, smelle=1, stoppe=1, bygge=1, bore=1, hakke=1, grave=1)
def _():
    """One of each, and only the sail to spare."""
    ceiling(1, 13, 21, 29)
    metal(0, 184, 88, 104); soft(184, 256, 88, 104); go_left(120, 136, 40, 88)
    soft(144, 256, 144, 184); hard(112, 256, 232, 520); hard(0, 80, 232, 520); hard(72, 120, 320, 520); pool(80, 112, 304, 320)
    plants((8,88,0),(80,88,1),(160,88,2),(224,88,3),(176,144,0),(232,144,1),(160,232,2),(224,232,0),(56,232,1))
    open_hatch(); return hut(16, 232, False)
solve(do(CLIMB, n=0), do(BORE, 142, 88, L, n=0), do(DIG, 200, 88, R), do(MINE, None, 144, L), do(STOP, 150, 232, L, nth=2, also=True), do(BUILD, 124, 232, L), do(POP, state=3, after=60))

@lev("INGEN PLANKER", 3, 60, 90, 240, 45, bore=2, grave=2)
def _():
    """Nothing to build with, and two drops, each too deep by a little."""
    ceiling(3, 13, 21, 29)
    soft(0, 128, 88, 152); soft(112, 208, 168, 208); hard(0, 256, 248, 520)
    plants((8,88,0),(96,88,1),(192,168,2),(24,248,3),(96,248,0),(168,248,1))
    open_hatch(); return hut(216, 248, False)
solve(do(DIG, 66, 88, R), do(BORE, None, 110, state=4), do(DIG, 148, 168, R), do(BORE, None, 192, state=4))

@lev("MASKINROMMET", 5, 60, 85, 300, 45, klatre=1, bygge=1, bore=2, hakke=1, grave=1)
def _():
    ceiling(1, 13, 21, 29)
    metal(0, 200, 88, 104); soft(200, 256, 88, 104); go_left(96, 112, 40, 88)
    metal(56, 256, 144, 160); soft(0, 56, 144, 184); catch(14, 16); hard(0, 256, 232, 520); go_right(128, 144, 160, 232)
    plants((8,88,0),(72,88,1),(136,88,2),(224,88,3),(80,144,0),(200,144,1),(64,232,2),(168,232,0))
    open_hatch(); return hut(208, 232, False)
solve(do(CLIMB, n=0), do(BORE, 118, 88, L, n=0), do(DIG, 212, 88, R), do(BUILD, 152, 144, L), do(MINE, 2, 144, R), do(BORE, 114, 232, R))

lev("TA DET ROLIG", 4, 60, 88, 360, 1, bygge=2)(pond)
solve(do(BUILD, 74, 136, R), do(BUILD, n=0, state=6))

@lev("NÅLEØYET", 5, 50, 100, 240, 45, hakke=2)
def _():
    """Between the steel, down to the right, and again to the left."""
    ceiling(1, 13, 21, 29)
    soft(0, 256, 72, 184); metal(136, 200, 80, 96); metal(80, 136, 128, 152)
    hard(0, 176, 176, 232); soft(168, 256, 232, 360); hard(0, 176, 224, 360); hard(0, 256, 408, 520)
    metal(200, 232, 264, 280); metal(136, 168, 248, 264)
    plants((8,72,0),(120,72,1),(224,72,2),(184,232,3),(16,408,0),(120,408,1),(232,408,2))
    open_hatch(); return hut(40, 408, False)
solve(do(MINE, 78, 72, R), do(MINE, 226, 232, L))

lev("VEKTLØS", 5, 60, 95, 300, 40, sveve=1, smelle=1, stoppe=1, bygge=2)(slope)
solve(do(GLIDE, n=0), do(STOP, 120, 96, R, n=1), do(BUILD, 248, 200, L, n=0), do(BUILD, n=0, state=6), do(POP, state=3, after=70))

@lev("SIKKSAKK", 5, 80, 92, 300, 45, grave=5)
def _():
    """The first one down must dig, on every floor, before the trap."""
    ceiling(1, 13, 21, 29)
    for i in range(5):
        y = 88 + 48 * i; metal(0, 256, y, y + 16)
        if i % 2: patch(40, 80, y, y + 16); catch(1, y // 8 - 2)
        else: patch(176, 216, y, y + 16); catch(28, y // 8 - 2)
        if i: x = 216 if i % 2 else 32; metal(x, x + 8, y - 32, y)
    hard(0, 256, 328, 520)
    plants((8,88,0),(120,88,1),(120,136,2),(152,184,3),(96,232,0),(136,280,1),(56,328,0),(168,328,2))
    open_hatch(); return hut(40, 328, False)
solve(*[do(DIG, x, 88 + 48 * i, d) for i, (x, d) in enumerate([(182, R), (70, L), (182, R), (70, L), (182, R)])])

@lev("HJEM TIL SLUTT", 5, 80, 88, 360, 45, klatre=1, smelle=2, stoppe=1, bygge=1, bore=2, hakke=1, grave=1)
def _():
    """All they have learnt, once more."""
    ceiling(1, 13, 21, 29)
    soft(0, 120, 88, 128); metal(0, 192, 176, 192); hard(224, 256, 176, 232)
    metal(96, 256, 256, 272); plug(0, 96, 256, 264); go_right(120, 136, 208, 256); hard(0, 256, 312, 520)
    plants((8,88,0),(88,88,1),(24,176,2),(160,176,3),(232,176,0),(24,256,1),(64,256,0),(200,256,2),(96,312,1),(160,312,3))
    open_hatch(); return hut(208, 312, False)
solve(do(DIG, 66, 88, R), do(BORE, None, 116, state=4), do(BUILD, 174, 176, R), do(STOP, 144, 176, R), do(POP, state=3, after=50),
      do(MINE, 248, 176, L), do(CLIMB, 170, 256, L), do(BORE, 106, 256, R), do(POP, 116, 256, L))
