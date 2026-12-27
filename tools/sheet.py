#!/usr/bin/env python3
"""sheet.py - the graphics in build/data as pictures, for looking at them.

  python tools/sheet.py    writes build/sheet-sprites.png, build/sheet-tiles.png
                           (each tile set) and build/level-N.png (whole levels)
"""
import os, sys
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "build", "data")
sys.path.insert(0, os.path.join(ROOT, "tools"))
from art_tiles import LOOKS
BASE = [0x21,0x49,0x92,0xF5,0xE9,0x12,0x5B,0xEC,0xFC,0xFE,0xA2,0x44,0x00,0xFF,0x06,0xAD]
def rgb(b): return ((b >> 5) * 255 // 7, (b >> 2 & 7) * 255 // 7, (b & 3) * 85)
def picture(data, w, h, pal=BASE, bg=None):
    im = Image.new("RGB", (w, h))
    for i in range(w * h):
        c = data[i // 2] >> (4 * (i & 1)) & 15
        im.putpixel((i % w, i // w), rgb(pal[bg if c == 0 and bg is not None else c]))
    return im
if __name__ == "__main__":
    s = open(os.path.join(D, "sprites.bin"), "rb").read(); n = 60
    out = Image.new("RGB", (15 * 10, 4 * 12 + 12), rgb(BASE[0]))
    for f in range(n): out.paste(picture(s[f // 6 * 256 + f % 6 * 40:][:40], 8, 10), (f % 15 * 10 + 1, f // 15 * 12 + 1))
    ic = open(os.path.join(D, "icons.bin"), "rb").read()
    for i in range(8): out.paste(picture(ic[i * 32:][:32], 8, 8, bg=1), (i * 12 + 1, 50))
    out.resize((out.width * 10, out.height * 10), 0).save(os.path.join(ROOT, "build", "sheet-sprites.png"))
    read = lambda n: open(os.path.join(D, n), "rb").read()
    def pal(n): p = list(BASE); p[0], p[15], p[7] = LOOKS[n][0], LOOKS[n][1], LOOKS[n][2][0]; return p
    out = Image.new("RGB", (max(LOOKS) * 150, 80), (90, 0, 90))
    for n in LOOKS:
        t = read(f"TILES{n}.DAT")
        for i in range(128): out.paste(picture(t[i * 32:][:32], 8, 8, pal(n)), ((n - 1) * 150 + i % 16 * 9 + 2, i // 16 * 9 + 2))
    out.resize((out.width * 3, out.height * 3), 0).save(os.path.join(ROOT, "build", "sheet-tiles.png"))
    levels = read("LEVELS.DAT")
    for l in range(len(levels) // 2176):
        h = levels[l * 2176:][:2176]; n = h[35]; t = read(f"TILES{n}.DAT"); out = Image.new("RGB", (256, 512))
        cell = {c: picture(t[c * 32:][:32], 8, 8, pal(n)) for c in set(h[128:])}
        for i, c in enumerate(h[128:]): out.paste(cell[c], (i % 32 * 8, i // 32 * 8))
        out.save(os.path.join(ROOT, "build", f"level-{l + 1}.png"))
