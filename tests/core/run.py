#!/usr/bin/env python3
"""run.py - tests of the drawing core, on the real program in MAME.

  python -I tests/core/run.py            all tests
  python -I tests/core/run.py speed      only tests whose name contains 'speed'

Exactness: the screen is compared pixel by pixel with a model that draws the
ground (map, mask, tiles) and the crabs from the machine's own memory.
Flicker: every video frame of a paced run may only hold pixels of the finished
picture before it or the one after it.
Speed: system ticks (16 ms) over 200 steps with no pacing.
"""
import os, random, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tiki import *

rnd = random.Random(7)
LEDGES = [(0, 78, 63), (48, 84, 119), (0, 86, 183)]
def spread(n=32):
    out = []
    for i in range(n):
        a, b, y = LEDGES[i % 3]; out.append((rnd.randrange(a, b), y, rnd.choice((1, -1))))
    return out
SPREAD = spread()
ONE = [(50, 183, 1)] * 32
# as a hatch leaves them: 12 pixels apart in marching rows
MARCH = [(2 + i * 6, 63, 1) for i in range(11)] + [(50 + i * 6, 119, 1) for i in range(10)] + [(4 + i * 6, 183, 1) for i in range(11)]
# no two crabs near each other, all falling: nothing can be shared
ALONE = [(2 + (i % 8) * 16 + (i // 8 % 2) * 6, 34 + (i // 8) * 44, 1) for i in range(32)]
# on every ledge of the level, so that each scroll position has crabs
DEEP = [(20 + (i * 37) % 70, (63, 119, 183, 239, 303, 367, 431, 487)[i % 8], 1 if i % 3 else -1) for i in range(32)]
CROWD = [(rnd.randrange(40, 52), 183, rnd.choice((1, -1))) for _ in range(32)]
BANDS = [(rnd.randrange(0, 120), rnd.randrange(20, 200), rnd.choice((1, -1))) for _ in range(32)]

def job_speed(name, crabs, stop=24, scroll=0, limit=128):
    # three runs: one is only a few steps, and a tick more or less is 3 ms a step
    again = (scene(crabs, stop, scroll) + [peek("work_ticks", 2), poke("t_halted", 0)]) * 2 if not scroll else []
    peeks, snaps = yield again + scene(crabs, stop, scroll) + STATE
    extra, peeks = peeks[:-NS], peeks[-NS:]; ticks = [p[0] | p[1] << 8 for p in extra + [peeks[2]]]
    seen = exact(name + " (picture)", peeks, snaps[-1])
    if not scroll: report(name + " (all in view)", seen == 32, f"{seen} of 32")
    ms = sum(ticks) / len(ticks) * TICK_MS / stop
    report(name, ms <= limit, f"{ms:.0f} ms a step, {1000 / ms:.1f} steps/s, limit {limit} ms")
def job_busy(name, crabs, own, limit):
    """Speed and picture with every crab's record changed: own(i) -> (offset, value)..."""
    s = scene(crabs, 2) + [peek("work_ticks", 2)] + [poke_at("crabs", i * 16 + a, v) for i in range(32) for a, v in own(i)]
    peeks, snaps = yield s + [poke("t_stop", 26, 0), poke("t_halted", 0), "until:%X:A5:3000" % SYM["t_halted"], "wait:3"] + STATE
    exact(name + " (picture)", peeks[1:], snaps[-1]); w = [p[0] | p[1] << 8 for p in (peeks[0], peeks[3])]
    ms = (w[1] - w[0]) * TICK_MS / 24; report(name, ms <= limit, f"{ms:.0f} ms a step, {1000 / ms:.1f} steps/s, limit {limit} ms")
def job_exact(name, crabs, stops=(1, 2, 7, 23)):
    s = []
    for n in stops: s += scene(crabs, n) + STATE + [poke("t_halted", 0)]
    peeks, snaps = yield s
    for i, n in enumerate(stops): exact(f"{name}, step {n}", peeks[i * NS:i * NS + NS], snaps[i])
def job_scroll():
    s = scene(DEEP, 1)
    stops = ((16, 1), (24, 1), (40, 1), (100, 1), (125, -1), (145, -1), (220, -1), (250, 0))
    for stop, d in stops:
        s += [poke("t_scroll", d), poke("t_stop", stop, 0), poke("t_halted", 0),
              "until:%X:A5:3000" % SYM["t_halted"], "wait:3"] + STATE + [peek("panel_off", 1), peek("pn_items", 20)]
    peeks, snaps = yield s
    plain = [[RGB[6]] * 256, [RGB[5]] * 256] + [[RGB[14]] * 256] * 46
    lines = []
    for n in range(len(stops)):
        q = peeks[n * (NS + 2):n * (NS + 2) + NS]; lines.append(q[1][0] | q[1][1] << 8)
        exact(f"scroll, stop {n + 1} at line {lines[-1]}", q, snaps[n])
        off, todo, low = peeks[n * (NS + 2) + NS][0], sum(peeks[n * (NS + 2) + NS + 1]), screen(snaps[n])[208:]
        ok = low == plain if off else low[:2] == plain[:2] and (todo > 0 or low[25][2] == RGB[2])
        report(f"scroll, panel {n + 1}", ok, "plain and in place" if off else f"in place, {todo} items still to draw")
    report("scroll, range", max(lines) == 304 and lines[-1] == 0, str(lines))
def job_edge():
    """No video frame may show a line at the view's edge that is not drawn yet. With
    no crabs and no cursor, a frame is a piece of the level as it is, or of two places
    next to each other if the view moved while the frame was being shown."""
    clear = [poke_at("crabs", i * 16, 0) for i in range(32)] + [poke("cur_col", 0)]
    look = [p for at in (0, 208, 304) for p in [poke("scroll", at & 255, at >> 8)] + STATE]      # (only for the model)
    peeks, snaps = yield scene([(100, 119, 1)] * 32, 1) + clear + look + [poke("scroll", 0, 0), poke("t_stop", 0, 0), poke("t_free", 2),
        poke("t_scroll", 1), poke("cur_wy", 146, 0), poke("t_halted", 0), "wait:10"] + ["snap"] * 110 + ["wait:60", poke("t_scroll", -1)] + ["snap"] * 150
    rgb = colours(peeks[7][0], peeks[8][0]); level = {}
    for i, at in enumerate((0, 208, 304)):
        pic, _ = model(*peeks[i * NS:i * NS + NS]); level.update((at + y, [rgb[c] for c in pic[y]]) for y in range(208))
    for name, part in (("down", snaps[3:113]), ("up", snaps[113:])):
        seen, bad = [], []
        for f in part:
            scr = screen(f)[:208]; off = {s: {y for y in range(208) if scr[y] != level[s + y]} for s in range(0, 305, 2)}
            at = min(off, key=lambda s: len(off[s])); seen.append(at)
            wrong = min((off[at] & off[s] for s in range(at - 8, at + 9, 2) if s in off), key=len)
            if wrong: bad.append((at, min(wrong), max(wrong)))
        moves = sum(a != b for a, b in zip(seen, seen[1:]))
        report(f"edge, scrolling {name}", not bad and moves > 40, f"{moves} moves in {len(part)} frames, {len(bad)} with lines not drawn" + (f", first (view at, from, to) {bad[:3]}" if bad else ""))
def job_smooth(name, crabs):
    """Hold the arrow in a paced run and read the scroll position every frame."""
    peeks, _ = yield scene(crabs, 2) + [poke("t_stop", 0, 0), poke("t_free", 2), poke("t_scroll", 1),
        poke("cur_wy", 146, 0), poke("t_halted", 0), "wait:6"] + [peek("scroll", 2)] * 90 + [peek("steps", 2)]
    pos = [p[0] | p[1] << 8 for p in peeks[:90]]
    pos = pos[:pos.index(max(pos)) + 1]
    at = [i for i in range(1, len(pos)) if pos[i] != pos[i - 1]]
    jump = max(pos[i] - pos[i - 1] for i in at); gap = max(b - a for a, b in zip(at, at[1:]))
    st = (peeks[90][0] | peeks[90][1] << 8) - 2
    report(f"smooth, {name}", jump <= 4 and gap <= 3,
           f"{len(at)} moves in {len(pos)} frames, at most {jump} lines and {gap} frames apart ({sum(b - a > 3 for a, b in zip(at, at[1:]))} over 3); {st / (98 / HZ):.1f} game steps/s")
def job_cursor(name, crabs):
    """The cursor crosses the scene; the final picture must be exact."""
    peeks, snaps = yield scene(crabs, 2) + [poke("t_free", 2), poke("t_stop", 60, 0), poke("t_halted", 0),
        "hold:Y12|#02|70", "wait:75", "hold:Y8|#08|100", "hold:Y9|#10|50", "wait:105", "hold:Y9|#80|40",
        "until:%X:A5:3000" % SYM["t_halted"], "wait:3"] + STATE
    exact(f"cursor, {name}", peeks, snaps[-1])
def job_flicker(name, crabs, lock=0, more=()):
    _, snaps = yield scene(crabs, 5) + [*more, poke("lock", lock), poke("t_stop", 0, 0), poke("t_free", 2), poke("t_halted", 0), "wait:20"] + ["snap"] * 60
    fr = [screen(p)[:208] for p in snaps]
    still = [i for i in range(1, len(fr)) if fr[i] == fr[i - 1]]
    bad = steps = 0
    for a, b in zip(still, still[1:]):
        if fr[a] == fr[b]: continue
        steps += 1
        for f in fr[a + 1:b]:
            for y in range(208):
                if f[y] == fr[a][y] or f[y] == fr[b][y]: continue
                bad += sum(p != q and p != r for p, q, r in zip(f[y], fr[a][y], fr[b][y]))
    report(f"flicker, {name}", bad == 0 and steps >= 5, f"{steps} steps over 60 frames, {bad} stray pixels")

JOBS = [("speed1", job_speed("speed, spread out", SPREAD)),
        ("speed2", job_speed("speed, crowd in 24 pixels", CROWD)),
        ("speed3", job_speed("speed, all in one spot", ONE)),
        ("speed5", job_speed("speed, marching 12 pixels apart", MARCH, 12)),
        ("speed6", job_speed("speed, all alone and falling", ALONE, 5)),
        ("speed4", job_speed("speed, marching and scrolling", MARCH, 12, 1, 160)),
        ("smooth1", job_smooth("marching", MARCH)), ("smooth2", job_smooth("crowd", CROWD)),
        ("exact1", job_exact("exact, falling anywhere", BANDS)),
        ("exact2", job_exact("exact, spread", SPREAD)),
        ("exact3", job_exact("exact, crowd", CROWD)),
        ("scroll", job_scroll()), ("edge", job_edge()), ("cursor1", job_cursor("spread", SPREAD)),
        ("cursor2", job_cursor("crowd", CROWD)),
        ("flicker1", job_flicker("spread", SPREAD)), ("flicker2", job_flicker("crowd", CROWD)),
        ("flicker3", job_flicker("cursor on a crab", SPREAD, 2)),
        ("flicker4", job_flicker("mining, boring and bursts", SPREAD, 0, [poke_at("crabs", i * 16, 9) for i in range(6)] +
            [poke_at("crabs", i * 16, 8) for i in range(6, 9)] + [poke_at("crabs", i * 16 + 13, 4, 3 + i % 5) for i in range(12, 22)])),
        ("busy1", job_busy("speed, marching, all with a countdown", MARCH, lambda i: ((13, 7), (14, 200)), 128)),
        ("busy2", job_busy("speed, 16 of 32 dig", MARCH, lambda i: ((0, (4, 9)[i % 4 // 2]),) if i % 2 else (), 160)),
        ("busy3", job_busy("speed, 6 of 32 dig", MARCH, lambda i: ((0, (4, 9)[i % 2]),) if i % 6 == 1 else (), 128))]
if __name__ == "__main__": run_jobs(JOBS, sys.argv[1] if len(sys.argv) > 1 else "")
