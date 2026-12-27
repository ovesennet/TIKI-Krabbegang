#!/usr/bin/env python3
"""try.py - play the levels in the simulator (sim.py), with their solutions.

  python tools/try.py              all levels, a line each
  python tools/try.py 11 13        these; what happened, too
  python tools/try.py 11-20 -p     ... and build/try.png: how they look

For each: what the solution brings home, how slow a player may be (every skill
given up to so many seconds late, nine games in ten still won), and how many games
in a hundred a player wins that gives any skill to anybody at any time.
"""
import os, random, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import art_tiles, draw, levels as game, sim
NAMES = "klatre sveve smelle stoppe bygge bore hakke grave".split()

def build():
    """All levels as sim.Level, without writing any file."""
    draw.sets.clear(); draw.levels.clear(); game.make(); pack = lambda t: bytes(r[i] | r[i + 1] << 4 for r in t for i in range(0, 8, 2))
    tiles = {n: b"".join(map(pack, t)).ljust(4096, b"\0")[:4096] + bytes(f).ljust(128, b"\0") for n, (t, f, _) in draw.sets.items()}
    return [sim.Level(r, tiles[r[35]]) for r in draw.levels], tiles
def meets(a, c, s, last):
    if a["at"] is not None: return c.n == a["n"] and s.steps >= a["at"]
    if a["n"] is not None and c.n != a["n"] or c.state != a["state"] or s.steps < last + a["after"]: return False
    if a["x"] is not None and c.x != a["x"] // 2 or a["d"] and c.d != a["d"]: return False
    if a["by"] and not any(q and q.state == 3 and (q.x - c.x) * c.d == a["by"] // 2 for q in s.slots): return False
    return (a["floor"] is None or abs(a["floor"] - 1 - c.y) <= a["near"]) and bool(sim.TAKES[c.state] & ~c.has & 1 << a["skill"])
def play(level, plan, late=None, tempo=None, say=None):
    """late: a function that gives each skill's delay in steps."""
    s = sim.Sim(level); s.rate = tempo or s.rate; todo = [dict(a, seen=set()) for a in plan]; due = []; last = 0
    def look():
        for a in list(todo):                            # the next one, and more if it says "also"
            if a is not todo[0] and due and not all(d[2]["also"] for d in due): return
            for c in s.slots:
                if c and meets(a, c, s, last):
                    a["seen"].add(c.n)
                    if len(a["seen"]) == a["nth"]: due.append((s.steps + (late() if late else 0), c, a)); todo.remove(a); break
            else:
                if not a["also"]: return
                continue
            if not a["also"]: return
    while not s.over():
        if not due or all(d[2]["also"] for d in due): look()
        while True:
            d = next((d for d in due if d[0] <= s.steps), None)
            if not d: break
            due.remove(d); _, c, a = d; ok = s.give(c, a["skill"]); last = s.steps
            if say: say(f"  step {s.steps:4}: {NAMES[a['skill']]:6} to crab {c.n} at {c.x * 2},{c.y + 1}{'>' if c.d > 0 else '<'}{'' if ok else '  REFUSED'}")
            if not due: look()                          # the same crab, perhaps, at the same time
        s.step()
    if say and (todo or due): say(f"  NOT DONE: {todo or due}")
    return s
def anyhow(level, seed):
    """A player without a plan."""
    r = random.Random(seed); s = sim.Sim(level); gap = r.choice((15, 30, 60, 120)); at = r.randrange(20, 200)
    while not s.over():
        if s.steps == at:
            at += r.randrange(1, 2 * gap); have = [k for k in range(8) if s.skills[k]]
            if have:
                k = r.choice(have); can = [c for c in s.slots if c and sim.TAKES[c.state] & ~c.has & 1 << k]
                if can: s.give(r.choice(can), k)
        s.step()
    return s.home >= level.need
def patience(l, plan, tempo):
    """For each skill: how many steps late it may be, when all the others are in time."""
    out = []
    for i in range(len(plan)):
        best = 0
        for d in (1, 2, 3, 4, 6, 8, 12, 16, 24, 40):
            k = iter(range(99))
            if play(l, plan, lambda: d if next(k) == i else 0, tempo).home < l.need: break
            best = d
        out.append(best)
    return out
def study(job):
    i, full = job; levels, _ = build(); l = levels[i]; plan = game.SOLVE[i + 1]; tempo = game.LEVELS[i][8]; out = []
    s = play(l, plan, tempo=tempo, say=out.append if full else None); idle = play(l, [])
    if full:
        why = {}
        for step, n, w, x, y in s.deaths: why.setdefault((w, x // 16 * 16, y), []).append((step, n))
        out += [f"  {w} at {x},{y + 1}: {len(v)} (step {v[0][0]}-{v[-1][0]}, crab {v[0][1]})" for (w, x, y), v in why.items()]
        out.append(f"  left at the end: " + " ".join(f"{c.n}:{c.x * 2},{c.y + 1}{'>' if c.d > 0 else '<'}s{c.state}" for c in s.slots if c)[:300])
    won = s.home >= l.need; slack = 0
    if won:
        r = random.Random(i)
        for d in (2, 4, 6, 8, 12, 16, 24, 32):
            if sum(play(l, plan, lambda: r.randrange(d + 1), tempo).home >= l.need for _ in range(20)) < 18: break
            slack = d
    if full and won: out.append(f"  each may be late by, steps: {patience(l, plan, tempo)}")
    luck = sum(anyhow(l, k) for k in range(60)) * 100 // 60
    head = (f"{'  ' if won and idle.home < l.need else '!!'}{i + 1:3} {l.name:22} set {l.set}  {s.home:2} of {l.crabs} home, needs {l.need} ({l.save} %), {len(s.log):2} skills, "
            f"{s.steps // 8:3} of {l.time} s, slack {slack / 8:.1f} s, luck {luck} %, idle {idle.home}")
    return "\n".join([head] + out)
def picture(numbers, levels, tiles):
    from PIL import Image, ImageDraw, ImageFont
    import sheet
    out = Image.new("RGB", (264 * len(numbers), 530), (90, 0, 90)); g = ImageDraw.Draw(out); g.font = ImageFont.truetype("arial.ttf", 11)
    for k, i in enumerate(numbers):
        l = levels[i]; raw = draw.levels[i]; p = list(sheet.BASE); look = art_tiles.LOOKS[l.set]; p[0], p[15], p[7] = look[0], look[1], look[2][0]
        cell = {c: sheet.picture(tiles[l.set][c * 32:][:32], 8, 8, p) for c in set(raw[128:])}
        for j, c in enumerate(raw[128:]): out.paste(cell[c], (k * 264 + j % 32 * 8, 14 + j // 32 * 8))
        g.text((k * 264 + 4, 1), f"{i + 1} {l.name}", (255, 255, 255))
    out.save(os.path.join(ROOT, "build", "try.png"))
if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "-p"]; levels, tiles = build(); want = []
    for a in args: lo, _, hi = a.partition("-"); want += range(int(lo) - 1, int(hi or lo))
    want = want or list(range(len(levels)))
    if "-p" in sys.argv: picture(want, levels, tiles)
    print("tiles used: " + ", ".join(f"set {n}: {len(t)}" for n, (t, _, _) in sorted(draw.sets.items())) + " (of 128)")
    with ProcessPoolExecutor(8) as pool:
        for text in pool.map(study, [(i, bool(args)) for i in want]): print(text, flush=True)
