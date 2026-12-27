"""art_tiles.py - the tile sets: what each kind of place is made of.

A new set takes an entry in LOOKS, PLANTS, HANGS, TRAPS and SETS and gets a file of
its own on the disk, TILES1.DAT to TILES9.DAT. Only one is in memory at a time.

A set gives textures (functions of x and the depth below the slab's top, so that
a slab looks the same wherever it lies), and small hand-drawn things. All repeat
every 16 pixels and stand on whole cells. 128 tiles must do for ten levels, and a material takes at
most 24 of them: 2 inside, 2 on top, 4 under, 16 at the ends.

Colours 0, 7 and 15 change from set to set (LOOKS); the others are the palette
in docs/TECHNICAL.md. A ground texture never uses 0: that would be a hole.
"""
SET_NAMES = {1: "strandhuler", 2: "jungelen", 3: "basalthallene", 4: "krateret", 5: "romstasjonen"}
# colour 0 (behind everything), 15 (accent), 7 in four steps (it glows), splash
LOOKS = {1: (0x21, 0xAD, (0xEC, 0xEC, 0xEC, 0xEC), 6), 2: (0x04, 0x54, (0x88, 0x88, 0x88, 0x88), 15),
         3: (0x01, 0xB7, (0x4E, 0x4E, 0x4E, 0x4E), 6), 4: (0x20, 0xA4, (0xEC, 0xE8, 0xE4, 0xE8), 8),
         5: (0x00, 0x6E, (0x1C, 0x18, 0x14, 0x18), 7)}

# --- helpers ----------------------------------------------------------------------------------
def brick(tex):
    """tex is 16x8. Each row of it is moved half its width from the one above: it
    looks like 16x16, but takes two tiles and not four."""
    return lambda x, y: tex((x + y // 8 * 8) % 16, y % 8)
def stones(*seeds):
    """Rounded stones that repeat that way: (edge distance, dx, dy) from the nearest seed."""
    table = {}
    for y in range(8):
        for x in range(16):
            d = sorted((((dx * 1.25) ** 2 + dy * dy) ** .5 / r, dx, dy) for sx, sy, r in seeds for row in range(-3, 4) for col in (-2, -1, 0, 1, 2)
                       for dx, dy in [(x - sx - col * 16 - row * 8, y - sy - row * 8)])
            table[x, y] = (d[1][0] - d[0][0], d[0][1], d[0][2])
    return lambda x, y: table[x % 16, y % 8]
def dots(*groups):
    """{(x, y): colour} from (colour, points...)."""
    return {q: g[0] for g in groups for q in g[1:]}

# --- 1: beach caves -----------------------------------------------------------------------------
SAND_DOTS = dots((11, (3,4),(4,4),(11,2)), (9, (4,3),(14,3),(8,5)), (13, (12,3)), (10, (13,4)))
@brick
def sand(x, y):
    if (x, y) in SAND_DOTS: return SAND_DOTS[x, y]
    return 15 if x < 11 and y == (6, 6, 7, 7, 7, 6)[x // 2] else 3
def sand_top(x, d): return (9, 9 if x % 5 else 3, 3)[d] if d < 3 else None
reef_at = stones((3, 3, 1.1), (11, 4, .9))
@brick
def reef(x, y):
    e, dx, dy = reef_at(x, y)
    return 12 if e < 1 else 2 if dy < 0 and dx <= 0 and e > 2 else 1
def reef_top(x, d): return (6, 5 if x % 4 else 6)[d] if d < 2 else 5 if d == 2 and x % 8 in (1, 2, 6) else None
def pool(top, body, specks, x, y):
    """Two tiles on top and two below, whatever the size of the pool."""
    if y < 4 and (x + 2 * y) % 8 < 5: return top[y]
    return specks[x % 16, y % 8] if (x % 16, y % 8) in specks else body
def water(x, y): return pool((13, 6, 6, 5), 5, dots((6, (2,6),(3,6),(9,5),(13,7),(6,7))), x, y)

# --- 2: the jungle ---------------------------------------------------------------------------------
soil_at = stones((3, 2, 1), (10, 5, 1.2))
@brick
def soil(x, y):
    e, dx, dy = soil_at(x, y)
    if (x, y) in ((10, 5), (11, 5), (10, 6)): return 2
    return 11 if e < 1.2 or (dx + dy) % 5 == 0 else 7
def grass(x, d):
    hang = (3, 4, 2, 3, 5, 3, 2, 4)[x % 8]
    return None if d >= hang else 8 if d == 0 and x % 8 in (1, 4) else 15 if d < hang - 1 else 5
@brick
def roots(x, y):
    # thick ones that run along, each with a light back and a dark gap below
    at = (y + (0, 0, 0, 1, 1, 2, 2, 2, 2, 2, 2, 1, 1, 0, 0, 0)[x]) % 8
    if at == 7: return 12
    if at == 1 and x % 8 not in (2, 7): return 3
    return 11 if at > 4 or (x, at) in ((4, 3), (5, 3), (12, 4), (13, 4), (9, 2)) else 7
def moss(x, d): return (15, 15 if x % 4 else 5, 15 if x % 8 in (2, 3, 6) else None)[d] if d < 3 else None
def swamp(x, y): return pool((15, 15, 5, 5), 5, dots((15, (3,6),(4,6),(11,5)), (14, (0,5),(1,5),(7,7),(8,7),(13,4),(14,4),(5,4))), x, y)

# --- 3: basalt halls --------------------------------------------------------------------------------
@brick
def slate(x, y):
    at = y % 4
    if y > 3: x = (x + 5) % 16
    if at == 3 or x == 0: return 14
    return 15 if at == 0 and 1 < x < 10 else 7
def slate_top(x, d): return (13 if x % 8 in (2, 3) else 15, 15, 7)[d] if d < 3 else None
def columns(x, y):
    x, right = x % 8, x % 16 >= 8
    if x == 0 or (y + 8 * right) % 16 == 15: return 12
    return 2 if x in (1, 2) or (y + 8 * right) % 16 == 0 else 1
def columns_top(x, d): return (15, 2)[d] if d < 2 and x % 8 else None
def deep(x, y): return pool((13, 6, 5, 14), 14, dots((5, (2,5),(3,5),(10,6),(11,6),(6,4),(14,4))), x, y)

# --- 4: the crater ----------------------------------------------------------------------------------
ASH_DOTS = dots((11, (2,4),(3,4),(9,6),(13,2),(14,2)), (7, (3,3),(14,1)), (3, (10,3),), (4, (7,1),(12,5)))
@brick
def ash(x, y):
    if (x, y) in ASH_DOTS: return ASH_DOTS[x, y]
    return 11 if y == 7 and x * 3 % 16 < 7 else 15
def ash_top(x, d): return (3, 7 if x % 3 else 15)[d] if d < 2 else None
lava_at = stones((3, 2, 1.25), (12, 5, .85))
@brick
def cracked(x, y):
    e, dx, dy = lava_at(x, y)
    if e < .8: return 7 if (x, y) not in ((8, 2), (7, 6), (15, 3)) and 2 < x < 14 else 12
    return 12 if e < 1.7 else 2 if dy < 0 and dx < 0 else 1
def cracked_top(x, d): return (2, 2 if x % 4 else 1, 1)[d] if d < 3 else None
def lava(x, y): return pool((8, 8, 8, 7), 7, dots((8, (1,5),(2,5),(3,5),(9,7),(10,7),(11,7),(6,6)), (4, (5,4),(13,5),(14,5),(7,7))), x, y)

# --- 5: the space station --------------------------------------------------------------------------------
@brick
def panel(x, y):
    # hull plates with a seam, a rivet and here and there a lit window
    if y == 7 or x == 15: return 12
    if y == 0 or x == 0: return 13 if (x + y) % 5 == 0 else 6
    return {(4, 3): 8, (5, 3): 8, (4, 4): 7, (5, 4): 8, (13, 2): 14, (13, 5): 14}.get((x, y), 14 if y == 6 else 15)
def deck(x, d): return (8 if (x + d) % 8 < 4 else 12) if d < 2 else None
@brick
def machine(x, y):
    # pipes over a dark hull, with lamps
    if y in (2, 3): return 13 if y == 2 and x % 8 == 3 else 2 if y == 2 else 5
    if x in (5, 6) and y > 3: return 6 if x == 5 else 5
    if (x, y) in ((10, 5), (12, 5)): return 7
    if (x, y) == (14, 5): return 4
    return 12 if y in (1, 4) or x == 7 and y > 3 else 1
def grating(x, d): return (13, 2 if x % 4 else 12, 1)[d] if d < 3 else None
def plasma(x, y): return pool((13, 7, 7, 5), 5, dots((7, (1,5),(2,5),(2,6),(9,4),(10,4),(10,5),(6,7)), (13, (14,6),)), x, y)

# --- the same in all sets, but for colours --------------------------------------------------------------
def steel(x, y):
    x, y = x % 8, y % 8
    if x == 7 or y == 7: return 12
    if x == 0 or y == 0: return 13
    return 12 if (x, y) in ((2, 2), (5, 2), (2, 5), (5, 5)) else 2
def shale(left, ground):
    def tex(x, y):
        x, y = x % 8, y % 8
        if y in (0, 7): return ground
        d = abs(2 * y - 7) // 2; at = x - d if left else 7 - x - d
        return 8 if at in (1, 2) else 12 if at == 3 else ground
    return tex

# --- small things, 8x8; '.' is empty --------------------------------------------------------------------
C = {"r": 4, "p": 10, "y": 8, "k": 12, "t": 6, "e": 5, "w": 13, "s": 9, "S": 3, "b": 11, "a": 15, "m": 7, "d": 1, "g": 2}
PLANTS = {
 1: [["........","r..r..r.","rr.r.r..",".r.rr..r","..rr..rr","r..r.rr.",".rrrrr..","...r...."],
     ["........","........","p..p..p.","p.pp.p..",".pp.p..p","..pppp..","...pp...","..pp...."],
     ["........","........","...S....","...S....",".SSwSSS.","..SSS...","..S.S...",".S...S.."],
     ["..e.....",".e...e..",".te..te.","..e...e.","..te.te.",".e...e..",".te.te..","..e..e.."]],
 2: [["a......a","aa.a..a.",".aaa.aa.","a..aaa..","aaa.a.aa","..aaaaa.","...aa...","...a...."],
     ["........","..rrr...",".rwrrr..","rrrrwrr.","..sss...","...s..r.","...s.rrr","..ss..s."],
     ["...y....","..yry...",".y.y....","...a..a.",".a.a.a..","..aaa...","...a....","...a...."],
     ["........","a.....a.",".a.a.a..",".a.a.a.a","a.aa.aa.",".aaaaa..","..aaa...","..aaa..."]],
 3: [["...w....","...wa...","..waa.w.","..wam.wa","w.wam.wa","wawamwam","wmwammam","wmwammam"],
     ["........","........","......p.","..w..pp.",".pp..ps.",".ps.ppsp",".psppssp","ppsppssp"],
     ["........","...g....","...g....","..gd....","..gd..g.","..gdd.gd",".ggdd.gd",".ggdd.gd"],
     ["........","........","........","..ttt...",".twttt..","ttttttt.","...a....","...a...."]],
 4: [["..g.....","..g..g..","g.g.g...",".gd.g..g","..gdg.g.","...gdd..","...gd...","..ggdd.."],
     ["........","....y...","...y....","....r...","...rm...","..kmyk..",".kkmkkk.","kkgkkkkk"],
     ["........","........","..sss...",".sssss..",".sksks..",".sssss..","..sks...","..s.s..."],
     ["........","........","...g....","..gdd...","..gdmd..",".gddmd..",".gdmddd.","ggdmdddd"]],
 5: [["...r....","...g....",".g.g.g..",".g.g.g..",".ggggg..","...g....","...d....","..ddd..."],
     ["........",".gggggg.",".gttttg.",".gtwttg.",".gttttg.",".gggggg.","..dyyd..",".dddddd."],
     ["......w.","g....w..","gg..g...","gwggg...",".gwgg...","..gggd..","....dd..","...dddd."],
     ["........",".SSSSSS.",".SbSSbS.",".SSbbSS.",".SSbbSS.",".SbSSbS.",".SSSSSS.",".bbbbbb."]]}
# hanging from the ceiling, two cells high; the left side touches at x = 8
HANGS = {
 1: ["e.......",".e......",".te.....","..e.....",".e......","te......",".e......",".te.....",
     "..e.....",".te.....",".e......","e.......","........","........","........","........"],
 2: ["a.......","a.......","aa......",".a......","aay.....",".a......",".aa.....","..a.....",
     "..aa....",".aa.....",".a......","yaa.....",".a......",".aa.....","..a.....",".rr....."],
 3: ["gggd....","ggd.....","ggd.....",".gd.....",".gd.....",".g......",".g......",".g......",
     "........",".t......","........","........","........","........","........","........"],
 4: ["ggdd....","gdmd....","gdm.....",".dm.....",".d......",".m......","........","........",
     ".y......","........","........","........","........","........","........","........"],
 5: ["gg......","dg......",".d......",".d......",".d......",".d......",".d......",".d......",
     "gggg....","yyyy....",".yy.....","........","........","........","........","........"]}
# far away, behind everything, in empty cells: (cells wide, rows, where in a level)
# the biggest first: what comes later fills the room that is left
SKY = {5: [(3, ["........................","........................",".........rrrrr..........",".......rrrSSSrr.........",
                "......rrSSSrrrrr....SS..",".....rrrrrrrrrppp.SSS...",".....rrSSSSrrrppSSS.....","....rrrrrrrrrpSSSp......",
                "....rrrrrrrSSSpppp......",".....rrrSSSrrpppp.......","....SSSSrSSSpppp........","..SSS..rrrrpppp.........",
                ".SS.....ppppp...........","........................","........................","........................"],
            [(26, 4), (3, 23), (21, 43), (7, 55)]),
           (1, ["........",".w......","........",".....g..","........","..t.....","........","......g."],
            [(3, 5), (20, 4), (28, 7), (11, 6), (2, 15), (14, 14), (24, 16), (9, 24), (17, 25), (29, 25), (5, 41), (12, 44), (21, 43), (27, 46), (3, 56), (15, 57), (26, 55), (19, 43)]),
           (1, ["....g...","........","........",".g....w.","......w.","........","...e....","........"],
            [(7, 8), (16, 6), (25, 5), (30, 14), (6, 17), (20, 15), (13, 26), (23, 26), (2, 45), (16, 41), (30, 42), (8, 54), (20, 58), (29, 59)])]}

# traps, two by two cells: open (waiting) and shut (just caught one)
TRAPS = {
 1: (["................","y..y..y..y..y..y","r..r..r..r..r..r","r..r..r..r..r..r","r..rr.r..r.rr..r",
      "rr..r.rr.r.r..rr",".r..r..r.r.r..r.",".rr.rr.rrr.r.rr.","..r..r.rrrrr.r..","..rr.rrrrrrrrr..",
      "...rrrprrprrr...","...rrrrrrrrr....","..pprrrrrrrrpp..","..ppprrprrrppp..",".pppppppppppppp.","pppppppppppppppp"],
     ["................","................","................","................","................",
      ".......yy.......",".....yrrrry.....","....rryrryrr....","...rrrrrrrrrr...","...rrprrrrprr...",
      "..rrrrrrrrrrrr..","..rrrrprrprrrr..","..pprrrrrrrrpp..","..ppprrprrrppp..",".pppppppppppppp.","pppppppppppppppp"]),
 2: (["................","aa............aa","aaaw........waaa","aarrw......wrraa",".arrrw....wrrra.",
      ".aarrrw..wrrraa.","..arrrrw.rrrra..","..aarrrrrrrraa..","...aarrrrrraa...","....aarrrraa....",
      ".....aaaaaa.....","a......aa......a","aaa....aa....aaa",".aaaa..aa..aaaa.","...aaaaaaaaaa...","......aaaa......"],
     ["................","................",".......aa.......","......aaaa......",".....aawaaa.....",
      "....aaawwaaa....","....aawrrwaa....","....aaawwaaa....","....aawrrwaa....",".....aawwaa.....",
      "......aaaa......","a......aa......a","aaa....aa....aaa",".aaaa..aa..aaaa.","...aaaaaaaaaa...","......aaaa......"]),
 3: (["gggg........gggg","gddgw......wgddg","gddgww....wwgddg","gddgw......wgddg","gddg........gddg",
      "gddgw......wgddg","gddgww....wwgddg","gddgw......wgddg","gddg........gddg","gddgw......wgddg",
      "gddgww....wwgddg","gddgw......wgddg","gggg........gggg","kkkkkkkkkkkkkkkk","gggggggggggggggg","dddddddddddddddd"],
     ["....gggggggg....","....gddwgddg....","mmmmgdwwwddgmmmm","mmmmgddwgddgmmmm","....gddggddg....",
      "....gddwgddg....","....gdwwwddg....","....gddwgddg....","....gddggddg....","mmmmgddwgddgmmmm",
      "mmmmgdwwwddgmmmm","....gddwgddg....","....gggggggg....","kkkkkkkkkkkkkkkk","gggggggggggggggg","dddddddddddddddd"]),
 4: (["................","................","................",".......g........","........g.......",
      ".......g........","................","......g.........",".......y........","......ymy.......",
      "....kkymmykk....","...kgkmmmmkgk...","..kggdkmmkdggk..",".kggdddkkdddggk.","kggdmddddddmddgk","ggddddmddmdddddg"],
     ["...y..yy...y....",".y...yyyy....y..","....yywwyy..y...","..y.yywwyyy.....","....yywwwyy..y..",
      ".y..yywwyyy.....",".....ywwwyy.y...","..y.yywwyy......","....yywwwyy.y...",".....ywwyy......",
      "....kkywwykk....","...kgkywwykgk...","..kggdkyykdggk..",".kggdddkkdddggk.","kggdmddddddmddgk","ggddddmddmdddddg"]),
 5: (["rr............rr","gg............gg","gdg..........gdg","gdm..........mdg","gdg..........gdg","gdg..........gdg",
      "gdm..........mdg","gdg..........gdg","gdg..........gdg","gdm..........mdg","gdg..........gdg","gdg..........gdg",
      "gddg........gddg","gdddg......gdddg","gyykkyykkyykkyyg","gkyykkyykkyykkyg"],
     ["yy............yy","gg............gg","gdg....m.....gdg","gdwwmmwwwmmwwwdg","gdg.ww..mww..gdg","gdg..........gdg",
      "gdg..mw..m...gdg","gdwwwwmmwwwwwwdg","gdg....w...m.gdg","gdg..........gdg","gdwwmwwwmmwwwwdg","gdg.m...ww...gdg",
      "gddg........gddg","gdddg......gdddg","gyykkyykkyykkyyg","gkyykkyykkyykkyg"])}

class Set:
    """The materials of a place."""
    def __init__(s, n, soft, hard, pool, shale_ground, hatch, wall, roof):
        s.n, s.soft, s.hard, s.pool, s.hatch, s.wall, s.roof = n, soft, hard, pool, hatch, wall, roof
        s.left, s.right = shale(True, shale_ground), shale(False, shale_ground)
        s.plants, s.hang, (s.open, s.shut), s.sky = PLANTS[n], HANGS[n], TRAPS[n], SKY.get(n, ())
#            soft: texture, top, underside; hard; pool; one-way; hatch: two stripes; hut: planks, gaps; roof: two colours
SETS = {1: Set(1, (sand, sand_top, 11), (reef, reef_top, 12), water, 15, (9, 10), (11, 12), (4, 10)),
        2: Set(2, (soil, grass, 11), (roots, moss, 12), swamp, 11, (15, 5), (7, 11), (15, 5)),
        3: Set(3, (slate, slate_top, 14), (columns, columns_top, 12), deep, 7, (15, 7), (1, 12), (2, 15)),
        4: Set(4, (ash, ash_top, 11), (cracked, cracked_top, 12), lava, 15, (2, 7), (11, 12), (4, 7)),
        5: Set(5, (panel, deck, 14), (machine, grating, 1), plasma, 1, (13, 15), (2, 1), (13, 6))}
for q in list(PLANTS.values()):
    for r in q:
        if len(r) != 8 or any(len(l) != 8 for l in r): raise SystemExit("plant is not 8x8: " + str(r))
for q in [t for p in TRAPS.values() for t in p]:
    if len(q) != 16 or any(len(l) != 16 for l in q): raise SystemExit("trap is not 16x16: " + str(q))
