"""sim.py - the rules of the game in Python, step for step as in src/game.

For making levels: a level is played in a fraction of a second, so that a solution
can be written as "the crab that walks right past x = 120 digs", and then tried
with a slow player's delays. tests/levels/sim.py holds it against the real program.

x is in pixels / 2, as in the program; the solutions in levels.py use pixels.
"""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLIMB, GLIDE, POP, STOP, BUILD, BORE, MINE, DIG = range(8)
WALK, FALL, STOPS, DIGS, BUILDS, SHRUG, CLIMBS, BORES, MINES, SPLAT, HOME, BURST, DROWN = range(1, 14)
TAKES = [0, 255, 7, 4, 127, 255 ^ 16, 255, 6, 255 ^ 32, 255 ^ 64, 0, 0, 0, 0]
WORKS = {STOP: STOPS, BUILD: BUILDS, BORE: BORES, MINE: MINES, DIG: DIGS}
F_STEEL, F_L, F_R, F_WATER, F_TRAP = 2, 4, 8, 16, 32
HOLE = ((0, -12, 2), (-1, -10, 3), (1, -10, 3), (-2, -7, 11), (2, -7, 11), (-1, 4, 3), (1, 4, 3), (0, 7, 2))

class Crab:
    __slots__ = "slot n state x y d count fell planks has fuse".split()

class Level:
    """A level as the program reads it: 2176 bytes, and its tile set's 4224."""
    def __init__(s, raw, tiles):
        s.name = raw[:24].split(b"\0")[0].decode("ascii").translate(str.maketrans("[\\]", "ÆØÅ"))
        w = lambda i: raw[i] | raw[i + 1] << 8
        s.crabs, s.save, s.time, s.rate, s.hatch, s.door = raw[24], raw[25], w(26), raw[28], (raw[29], w(30)), (raw[32], w(33))
        s.set, s.skills = raw[35], list(raw[40:48])
        s.traps = [(raw[49 + i * 10], raw[50 + i * 10]) for i in range(raw[48])]
        fl = tiles[4096:]; s.flags = [fl[c & 127] for c in raw[128:]]
        s.mask = bytearray(256 * 520)
        for i, c in enumerate(raw[128:]):
            if not fl[c] & 1: continue
            for j in range(8):
                for k in range(4):
                    b = tiles[c * 32 + j * 4 + k]; at = (i // 32 * 8 + j) * 256 + i % 32 * 8 + k * 2
                    s.mask[at], s.mask[at + 1] = b & 15 != 0, b >> 4 != 0
        s.need = -(-s.save * s.crabs // 100)

class Sim:
    def __init__(s, level):
        s.L = level; s.mask = bytearray(level.mask); s.flags = level.flags
        s.slots = [None] * 32; s.out = s.home = s.dead = s.stops_n = s.fuses = s.steps = s.born = 0
        s.stops = []; s.togo = level.crabs; s.rate = level.rate; s.sec = level.time; s.sub = 8; s.wait = 8
        s.skills = list(level.skills); s.twait = [0] * len(level.traps); s.block = 0; s.refused = 0
        s.log = []; s.deaths = []
    # --- ground
    def look(s, x, y):
        r = 0; at = y * 256 + x * 2
        for px in range(x * 2, x * 2 + 8):
            if s.mask[at]:
                r |= 1
                if s.flags[(y >> 3) * 32 + (px >> 3)] & s.block: return 3
            at += 1
        return r
    def edit(s, x, y, n, put):
        for l in range(y, y + n):
            if not 0 <= l < 512: continue
            at = l * 256
            for px in range(x * 2, min(x * 2 + 8, 256)):
                if put: s.mask[at + px] = 1
                elif not s.flags[(l >> 3) * 32 + (px >> 3)] & s.block: s.mask[at + px] = 0
    def solid(s, x, y): return s.mask[y * 256 + x * 2]
    # --- a step
    def give(s, c, k):
        if not s.skills[k] or c.state == 0 or not TAKES[c.state] & ~c.has & 1 << k: s.refused += 1; return False
        s.skills[k] -= 1; s.log.append((s.steps, c.slot, k))
        if k < STOP:
            c.has |= 1 << k
            if k == POP: c.fuse = 40; s.fuses += 1
            return True
        if k == STOP: s.stops_n = 1
        c.state, c.count, c.planks = WORKS[k], 0, 12
        return True
    def step(s):
        if s.togo:
            s.wait -= 1
            if s.wait == 0:
                s.wait = 1
                for i, c in enumerate(s.slots):
                    if c is None:
                        c = s.slots[i] = Crab(); c.slot, c.n, c.state = i, s.born, FALL; c.x, c.y = s.L.hatch
                        c.d, c.count, c.fell, c.planks, c.has, c.fuse = 1, 0, 0, 0, 0, 0
                        s.born += 1; s.out += 1; s.togo -= 1; s.wait = (99 - s.rate >> 2) + 3
                        break
        s.sub -= 1
        if s.sub == 0: s.sub = 8; s.sec = max(0, s.sec - 1)
        for i, w in enumerate(s.twait):
            if w: s.twait[i] = w - 1
        if s.stops_n:
            s.stops = [(c.x, c.y) for c in s.slots if c and c.state == STOPS]; s.stops_n = len(s.stops)
        s.fuses = 0
        for c in s.slots:
            if c is None: continue
            if c.fuse and c.state < SPLAT:
                s.fuses += 1; c.fuse -= 1
                if c.fuse == 0: s.burst(c)
            DO[c.state](s, c)
            if 0 < c.state < SPLAT:
                f = s.flags[(c.y >> 3) * 32 + (c.x + 2 >> 2)]
                if f & F_WATER: c.state, c.count = DROWN, 0; c.y = c.y // 8 * 8 + 1; s.die(c, "drown")
                elif f & F_TRAP: s.trap(c)
            if c.state == 0: s.slots[c.slot] = None
        s.steps += 1
    def over(s):
        if s.sec == 0: return True
        if s.togo: return False
        if s.out == 0: return True
        if s.stops_n != s.out or s.fuses: return False
        return s.out == 1 or not s.skills[POP]
    def die(s, c, why): s.dead += 1; s.deaths.append((s.steps, c.n, why, c.x * 2, c.y))
    def retire(s, c): c.state = 0; s.out -= 1
    def trap(s, c):
        for i, (cx, cy) in enumerate(s.L.traps):
            if cx * 4 + 2 == c.x and not ((cy + 1) * 8 ^ c.y) & 0xF8:
                if s.twait[i] == 0: s.twait[i] = 12; s.die(c, "trap"); s.retire(c)
                return
    def burst(s, c):
        c.state, c.count = BURST, 0; s.die(c, "burst"); s.block = F_STEEL
        for dx, dy, n in HOLE:
            if 0 <= c.x + dx < 125: s.edit(c.x + dx, c.y + dy, n, 0)
    def fall_off(s, c): c.state, c.fell = FALL, 0
    def stands(s, c): return s.mask[(c.y + 1) * 256 + (c.x + 2) * 2]
    def walk(s, c):
        x = c.x + c.d
        if not 0 <= x < 125: c.d = -c.d; return
        if s.stops_n:
            for sx, sy in s.stops:
                if 1 <= (sx - x) * c.d <= 3 and -7 <= c.y - sy <= 7: c.d = -c.d; return
        at = c.y * 256 + (x + 2) * 2; m = s.mask
        if m[at]:
            for b in range(1, 7):
                if not m[at - b * 256]: c.x = x; c.y -= b; break
            else:
                if c.has & 1: c.state = CLIMBS
                else: c.d = -c.d
                return
        else:
            c.x = x
            for b in range(4):
                at += 256
                if m[at]: c.y += b; break
            else: s.fall_off(c); return
        s.door(c)
    def door(s, c):
        if c.x == s.L.door[0] and 0 <= s.L.door[1] - c.y < 4: c.state, c.count = HOME, 0; s.home += 1
    def to_walk(s, c): c.state = WALK; s.door(c)
    def fall(s, c):
        v = 3 if c.has & 2 and c.fell >= 12 else 6; at = c.y * 256 + (c.x + 2) * 2
        for i in range(v):
            at += 256
            if s.mask[at]:
                c.fell = min(255, c.fell + i); c.y += i
                if not c.has & 2 and c.fell > 64: c.state, c.count = SPLAT, 0; s.die(c, "fall")
                else: s.to_walk(c)
                return
        c.fell = min(255, c.fell + v); c.y += v
        if c.y >= 500: s.die(c, "out"); s.retire(c)
    def stop(s, c):
        if not s.stands(c): s.fall_off(c)
    def dig(s, c):
        s.block = F_STEEL | F_L | F_R; g = s.look(c.x, c.y + 1)
        if g == 0: s.fall_off(c); return
        if g & 2: s.to_walk(c); return
        c.count += 1
        if c.count < 4: return
        c.count = 0
        if c.y >= 500 or s.look(c.x, c.y + 2) & 2: s.to_walk(c); return
        s.edit(c.x, c.y + 1, 2, 0); c.y += 2
    def build(s, c):
        if not s.stands(c): s.fall_off(c); return
        c.count += 1
        if c.count < 6: return
        c.count = 0; x = c.x + 2 * c.d
        if not 0 <= x < 125 or c.y < 24: s.to_walk(c); c.d = -c.d; return
        if s.solid(x + 2, c.y - 2): s.to_walk(c); return
        if s.solid(x + 2, c.y - 11): s.to_walk(c); c.d = -c.d; return
        s.edit(c.x + 2 if c.d > 0 else c.x - 1, c.y - 1, 2, 1)
        c.x = x; c.y -= 2; c.planks -= 1
        if c.planks == 0: c.state = SHRUG
    def shrug(s, c):
        if not s.stands(c): s.fall_off(c); return
        c.count += 1
        if c.count >= 8: s.to_walk(c)
    def climb(s, c):
        for _ in range(2):
            if c.y < 10 or s.solid(c.x + 2, c.y - 10): c.d = -c.d; s.fall_off(c); return
            c.y -= 1
            if not s.solid(c.x + c.d + 2, c.y): c.x += c.d; s.to_walk(c); return
    def ahead(s, c, every):
        if not s.stands(c): s.fall_off(c); return
        c.count += 1
        if c.count < every: return
        c.count = 0; s.block = F_STEEL | (F_L if c.d > 0 else F_R); x = c.x + c.d
        if not 0 <= x < 125: s.to_walk(c); return
        return x + 1                                    # (never 0)
    def bore(s, c):
        x = s.ahead(c, 3)
        if not x: return
        x -= 1
        if any(s.look(x, c.y + l) & 2 for l in (-9, -5, -1)): s.to_walk(c); return
        for i in (2, 4):
            e = c.x + i * c.d
            if not 0 <= e < 125: break
            if any(s.look(e, c.y + l) for l in (-9, -5, -1)): c.x = x; s.edit(x, c.y - 9, 10, 0); return
        s.to_walk(c)
    def mine(s, c):
        x = s.ahead(c, 4)
        if not x: return
        x -= 1
        if any(s.look(x, c.y + l) & 2 for l in (-9, -4, 2)) or c.y >= 499: s.to_walk(c); return
        c.y += 2; c.x = x; s.edit(x, c.y - 11, 12, 0)
    def end(s, c):
        c.count += 1
        if c.count >= 6: s.retire(c)
DO = [None, Sim.walk, Sim.fall, Sim.stop, Sim.dig, Sim.build, Sim.shrug, Sim.climb, Sim.bore, Sim.mine] + [Sim.end] * 4

def load(where="data"):
    d = os.path.join(ROOT, "build", where); read = lambda n: open(os.path.join(d, n), "rb").read()
    raw = read("LEVELS.DAT"); raws = [raw[i:i + 2176] for i in range(0, len(raw), 2176)]
    return [Level(r, read(f"TILES{r[35]}.DAT")) for r in raws]
