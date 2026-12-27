#!/usr/bin/env python3
"""make-data.py - generate the levels, their tiles, crab sprites, icons and ROM font.

Draws each level as a 256x512 picture in two layers (ground, decoration), cuts
them into 8x8 tiles, at most 128 different ones in a tile set, and writes to
build/data:

  LEVELS.DAT   for each level: 128 bytes of numbers (src/game/level.asm), then
               32 x 64 tile numbers
  TILES1.DAT   ... a file for each tile set: 128 x 32 bytes, 4bpp (low nibble =
               left pixel), then 128 flags: 1 = solid (its non-zero pixels are
               ground), 2 = steel, 4 / 8 = may only be dug going left / right,
               16 = water, 32 = trap
               The colours and shapes are in art_tiles.py, the levels in levels.py.
  tiles.txt    (build/testdata only) the numbers of some plain tiles in set 1
  sprites.bin  40-byte frames, 6 in every 256 bytes, 8x10 pixels, 4bpp, 0 = transparent
  icons.bin    (both from art_sprites.py) 8 skill icons, 8x8 pixels, 4bpp, 0 = the button's face
  font.bin     96 glyphs of 8 bytes, from the TIKI ROM
"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from art_sprites import K, KI, ICON, frames
from art_tiles import LOOKS
from draw import *
import levels as game
OUT = os.path.join(ROOT, "build", "data")

# --- the tests' own levels, whose layouts must stay as they are ---------------------
def layout_a(name, n):
    use(n); fresh(); ceiling(3, 13, 21, 29)
    soft, hard = kit.soft, kit.hard
    slab(0, 168, 64, 88, soft)
    slab(88, 232, 120, 144, hard)                        # a deadly gap at its right end
    slab(0, 40, 104, 120, soft)
    slab(0, 184, 184, 208, soft)
    slab(0, 120, 240, 264, hard)                         # only under the left part
    slab(0, 184, 304, 328, soft)
    slab(176, 256, 288, 336, hard)                       # 16 pixels up: too high to climb
    slab(0, 208, 432, 456, soft)
    slab(0, 256, 488, 520, hard)
    for x, y, k in ((8,64,0),(144,64,1),(120,120,2),(16,184,1),(96,184,3),(24,240,0),(40,304,2),(136,304,3),
                    (184,288,1),(80,432,0),(24,488,3),(160,488,1)): plant(x, y, k)
    hatch(); door = hut(208, 288); sky()
    level(name, 20, 60, 240, 40, door, [0, 0, 0, 3, 4, 0, 0, 4])
def layout_b(name, n):                                   # all the skills
    use(n); fresh(); ceiling(1, 11, 17, 25)
    soft, hard = kit.soft, kit.hard
    slab(0, 256, 80, 104, soft)
    block(0, 27, 12, 13, steel, STEEL)                   # no way down but at the far right
    block(18, 21, 5, 10, kit.left, ONLY_L)               # over it, and dig back
    slab(56, 256, 152, 176, hard)
    slab(96, 256, 232, 256, soft)
    slab(0, 64, 224, 304, hard)
    slab(104, 256, 256, 304, hard)
    block(8, 13, 33, 37, kit.pool, WATER)
    slab(0, 256, 296, 328, hard)
    slab(40, 200, 392, 416, soft)
    slab(0, 256, 488, 520, hard)
    caught = [trap(17, 17)]
    for x, y, k in ((8,80,0),(192,80,1),(72,152,3),(224,152,2),(200,232,0),(80,392,3),(144,392,2),(24,488,0),(160,488,1)): plant(x, y, k)
    hatch(); door = hut(8, 224, False); sky()
    level(name, 10, 50, 300, 50, door, [3, 10, 4, 3, 4, 4, 3, 3], traps=caught)
def test_pack():
    layout_a("PRØVETUR", 1); layout_b("SMAKEBITER", 2); layout_a("SØYLEHALLEN", 3)
    layout_b("PÅ KRATERKANTEN", 4); layout_b("ROMSTASJONEN", 5)
def pack(rows): return bytes(r[i] | r[i + 1] << 4 for r in rows for i in range(0, 8, 2))
sprites = b"".join(pack([[K[c] for c in r] for r in f]) for f in frames)

icons = b"".join(pack([[KI[c] for c in r] for r in f]) for f in ICON)

# --- ROM font: chain of (width, n, rows) records from $20 ------------------------
rom = open(os.path.join(ROOT, "roms", "tiki100", "tikirom-2.03w.u10"), "rb").read()
at, font = 0x1A19, b""
for code in range(0x20, 0x80):
    if rom[at] != 6: raise SystemExit("ROM font chain broken")
    n = rom[at + 1]; rows = list(rom[at + 2: at + 2 + n]); at += 2 + n
    if n > 8 and 0 in rows: rows.remove(0)
    font += bytes((r >> 1) & 0x7C for r in (rows + [0] * 8)[:8])

os.makedirs(OUT, exist_ok=True)
def save(name, data, size):
    if len(data) > size: raise SystemExit(f"{name}: {len(data)} bytes, limit {size}")
    os.makedirs(os.path.dirname(os.path.join(OUT, name)), exist_ok=True)
    open(os.path.join(OUT, name), "wb").write(data.ljust(size, b"\0"))
def write_pack(where, make):
    """A pack of levels with the tile sets they use."""
    sets.clear(); levels.clear(); make(); named = ""
    if where:                       # some plain tiles the tests build with
        use(1); plain = lambda tex: tuple(tuple(tex(x, y) for x in range(8)) for y in range(8))
        for n, t, f in (("steel", steel, STEEL | SOLID), ("left", kit.left, ONLY_L | SOLID), ("right", kit.right, ONLY_R | SOLID),
                        ("water", kit.pool, WATER), ("sand", kit.soft[0], SOLID)): named += f"{n} {add_tile(plain(t), f)}\n"
        save(where + "tiles.txt", named.encode(), len(named))
    for n, (t, f, _) in sets.items():
        if len(t) > 128: raise SystemExit(f"tile set {n}: {len(t)} different tiles, at most 128 fit")
        save(f"{where}TILES{n}.DAT", b"".join(map(pack, t)).ljust(4096, b"\0") + bytes(f), 4096 + 128)
    save(where + "LEVELS.DAT", b"".join(levels), len(levels) * 2176)
write_pack("../testdata/", test_pack)
write_pack("", game.make)
# where each frame is, and the countdown's digits: 7 lines of 2 bytes, white on black
DIGIT = {1: "010 110 010 010 111", 2: "111 001 111 100 111", 3: "111 001 111 001 111", 4: "101 101 111 001 001", 5: "111 100 111 001 111"}
inc = f"sprite_tab:\n" + "".join(f"    defw SPRITES + {f // 6 * 256 + f % 6 * 40}\n" for f in range(92)) + "fuse_digits:\n"
for d in range(1, 6):
    rows = ["kkkk"] + ["".join("w" if b == "1" else "k" for b in r) + "k" for r in DIGIT[d].split()] + ["kkkk"]
    inc += "    defb " + ", ".join(str(K[r[i]] | K[r[i + 1]] << 4) for r in rows for i in (0, 2)) + "\n"
# the sets' colours: 0, 15, four steps of 7, and the splash of one that drowns
inc += "looks:\n" + "".join("    defb " + ", ".join(map(str, (a, b, *glow, splash))) + "\n" for a, b, glow, splash in (LOOKS[n] for n in sorted(LOOKS)))
open(os.path.join(OUT, "tables.inc"), "w", newline="\n").write(inc)
save("sprites.bin", b"".join(sprites[i:i + 240].ljust(256, b"\0") for i in range(0, len(sprites), 240)), 4096)
save("font.bin", font, 768)
save("icons.bin", icons, 256)
print(f"make-data: {len(levels)} levels, {' + '.join(str(len(t)) for t, _, _ in sets.values())} tiles, {len(frames)} sprite frames")
