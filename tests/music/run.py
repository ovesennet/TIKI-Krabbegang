#!/usr/bin/env python3
"""music/run.py - the menus' tune, in MAME, from what is written to the AY.

  python tests/music/run.py [part of a test's name]

- The whole tune, and on into its second round: every tick of all three channels must
  be as the model in make-music.py has it, and the ticks must come evenly.
- It goes on while pages are drawn, lets effects in, obeys L, stops before a level
  and while the disk is read, and begins again after a level.
"""
import importlib, os, sys
os.environ["TIKI_PACK"] = "game"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "..", "tools")]
from tiki import *
make = importlib.import_module("make-music")
WORK = os.path.join(ROOT, "build", "work.dsk"); TICK = .016
UP, DOWN, RIGHT, LEFT, BRYT, L = "hold:Y9|#10|6", "hold:Y9|#80|6", "hold:Y12|#02|6", "hold:Y8|#08|6", "hold:Y1|#04|6", "hold:Y6|#40|6"
def go(name, steps, disk=WORK):
    p, f = mame("m" + name, ["MENU", "ay", *steps], disk); ay = []
    for l in open(os.path.join(OUT, "m" + name, "log.txt"), encoding="utf-8", errors="replace"):
        w = l.replace(",", ".").split()
        if len(w) == 4 and w[0] == "ay": ay.append((float(w[1]), int(w[2]), int(w[3])))
    bad = [a for a in ay if a[1] not in (*range(11), 14) or a[1] == 7 and a[2] & 0xC0 != 0x40]
    hang, on = 0, {8: None, 9: None, 10: None}
    for t, r, v in ay:
        if r in on:
            if on[r]: hang = max(hang, t - on[r])
            on[r] = t if v else None
    report(name + ", the AY's rules", ay and not bad and hang < .11, f"{len(ay)} writes, {len(bad)} forbidden, longest unattended tone {hang * 1000:.0f} ms")
    return p, f, ay
def ticks(ay):
    """The music's ticks: each ends with channel C's volume. Time, and what each channel has."""
    r, out, c_tone = {}, [], False
    for t, reg, v in ay:
        r[reg] = v
        if reg in (4, 5): c_tone = True
        if reg == 10 and c_tone:                                    # (music_stop writes the volume alone)
            c_tone = False; m = r.get(7, 0x7F)
            out.append((t, [(1 - (m >> c & 1), 1 - (m >> c + 3 & 1), r.get(6, 0), r.get(2 * c, 0) | r.get(2 * c + 1, 0) << 8, r.get(8 + c, 0)) for c in range(3)]))
    return out
def same(got, want): return got[4] == want[4] and (not want[4] or got[:2] == want[:2] and (not want[0] or got[3] == want[3]) and (not want[1] or got[2] == want[2]))
def runs(tk):
    """Cut where the music was away."""
    out = []
    for x in tk:
        if out and x[0] - out[-1][-1][0] < 5 * TICK: out[-1].append(x)
        else: out.append([x])
    return out

def t_tune():
    n = make.LENGTH + 200; p, f, ay = go("tune", [at_screen(6), "wait:%d" % (n * TICK * 51 + 60)]); tk = ticks(ay)[:n]; want = make.play(make.build(), n)
    bad = [(i, c) for i, (_, g) in enumerate(tk) for c in range(3) if not same(g[c], want[i][c])]
    report("tune, every tick as written", len(tk) == n and not bad, f"{len(tk)} ticks of 3 channels, {len(bad)} wrong {bad[:3]}")
    gap = [b[0] - a[0] for a, b in zip(tk, tk[1:])]
    report("tune, even", max(gap) < 1.2 * TICK and abs((tk[-1][0] - tk[0][0]) / (n - 1) / TICK - 1) < .01, f"{min(gap) * 1000:.1f}-{max(gap) * 1000:.1f} ms between ticks, {n * TICK:.0f} s")
def t_pages():
    """Through the pages: the tune goes on in all of them, and effects are heard."""
    s = [at_screen(6), "wait:60", SPACE, at_screen(1), "wait:60", DOWN, "wait:25", SPACE, at_screen(3), "wait:30", RIGHT, "wait:30", SPACE, "wait:40", BRYT, at_screen(1), "wait:30", DOWN, "wait:20", SPACE, at_screen(4), "wait:60", SPACE, "wait:60", SPACE, at_screen(1), "wait:60"]
    p, f, ay = go("pages", s); tk = ticks(ay); want = make.play(make.build(), len(tk)); r = runs(tk)
    c = sum(not same(g[2], want[i][2]) for i, (_, g) in enumerate(tk)); ab = [i for i, (_, g) in enumerate(tk) if not (same(g[0], want[i][0]) and same(g[1], want[i][1]))]
    report("pages, the melody goes on through all of them", len(r) == 1 and not c and len(tk) > 500, f"{len(r)} run of {len(tk)} ticks, {c} wrong")
    report("pages, effects take a channel and give it back", 20 < len(ab) < 150 and len(tk) - ab[-1] > 20, f"{len(ab)} ticks with an effect on A or B")
    gap = [b[0] - a[0] for a, b in zip(tk, tk[1:])]; late = sum(g > 1.9 * TICK for g in gap)
    report("pages, no tick is lost while they are drawn", not late, f"longest {max(gap) * 1000:.1f} ms, {late} lost")
def t_level():
    """L off and on; before a level; and back in the menu."""
    look = [peek("mus_on", 1), peek("song_in", 1)]
    s = [at_screen(6), "wait:60", SPACE, at_screen(1), "wait:60", L, "wait:60", *look, L, "wait:60", *look, SPACE, at_screen(2), "wait:60", *look, BRYT, at_screen(1), "wait:60", *look, SPACE, at_screen(2), "wait:20",
         *START, "wait:150", *look, BRYT, at_screen(1), "wait:100", *look, "snap"]
    p, f, ay = go("level", s); got = [(p[i][0], p[i + 1][0]) for i in range(0, len(p), 2)]
    report("level, off with L and before a level, on in the menu", got == [(0, 1), (1, 1), (0, 1), (1, 1), (0, 0), (1, 1)], str(got))
    r = runs(ticks(ay)); first = sum(map(len, r[:-1])); want = make.play(make.build(), first)
    tk = [x for y in r[:-1] for x in y]; c = sum(not same(g[2], want[i][2]) for i, (_, g) in enumerate(tk))
    report("level, goes on where it stopped", len(r) == 4 and not c, f"{[len(x) for x in r]} ticks at a time, {c} wrong")
    want = make.play(make.build(), len(r[-1])); c = sum(not same(g[2], want[i][2]) for i, (_, g) in enumerate(r[-1])); report("level, begins again after a level", not c and len(r[-1]) > 60, f"{c} wrong of {len(r[-1])}")
def t_skip():
    """The picture cut short, no file, and the game with neither."""
    p, f, ay = go("skip", ["wait:165", "hold:Y1|#10|25", at_screen(1), "wait:60", peek("mus_on", 1), peek("where", 1)]); report("skip, the music comes with the menu", [x[0] for x in p] == [1, 1], str([x[0] for x in p]))
    p, f, ay = go("none", [at_screen(1), "wait:30", peek("mus_on", 1), DOWN, "wait:20", peek("menu_at", 1), peek("song_in", 1)], os.path.join(ROOT, "build", "game.dsk")); report("none, a menu without music", [x[0] for x in p] == [0, 1, 2], str([x[0] for x in p]))

if __name__ == "__main__":
    want = sys.argv[1] if len(sys.argv) > 1 else ""
    def run(j):
        try: j[1]()
        except (SystemExit, Exception) as e: report(j[0], False, f"{type(e).__name__}: {e}")
    with ThreadPoolExecutor(4) as pool: list(pool.map(run, [(n, f) for n, f in list(globals().items()) if n.startswith("t_") and want in n]))
    print(f"{sum(results)} of {len(results)} passed"); sys.exit(not all(results))
