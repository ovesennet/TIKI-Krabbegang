#!/usr/bin/env python3
"""levels/run.py - can the game's own levels be won?

  python tests/levels/run.py [part of a test's name]

Every level is won in the real program with the solution in tools/levels.py: the
simulator turns it into steps, and the program must end with the same result. The
first two are also played at normal speed with real key presses, half a second or
more apart, and nobody may die on them, whatever is dug and wherever.
"""
import importlib, os, sys
os.environ["TIKI_PACK"] = "game"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "..", "tools")]
from tiki import *
import levels as game, sim
tryout = importlib.import_module("try")
LEVELS = sim.load()

TAB, GIVE = ["hold:Y11|#08|10", "wait:30"], ["hold:Y1|#10|10", "wait:30"]
KEY5 = ["hold:Y4|#10|10", "wait:30"]
def secs(n): return ["wait:%d" % (n * 50)]
def begin(level):
    """From the menu straight to a level."""
    return ["MENU", at_screen(6), "wait:3", SPACE, at_screen(1), "wait:3"][:1] + [at_screen(1), "wait:3", poke("sv_opened", 40), poke("level_no", level - 1), SPACE, at_screen(2), "wait:12"]
def t_won(level):
    l = LEVELS[level - 1]; tempo = game.LEVELS[level - 1][8]; s = tryout.play(l, game.SOLVE[level], tempo=tempo)
    b = [v for a, c, k in s.log for v in (a & 255, a >> 8, c, k)] + [0, 0]
    p, f = yield (begin(level) + [poke("t_free", 1), poke("t_script", *b), poke("t_stop", 1, 0)] + START[:1] +
                  ["until:%X:A5:3000" % SYM["t_halted"], peek("lv_name", 35), peek("lv_skills", 8), poke("rate", tempo or l.rate), poke("t_stop", 0, 0), poke("t_halted", 0),
                   "until:%X:02:9000" % SYM["phase"], "wait:20", peek("n_home", 2), peek("steps", 2), peek("won", 1), peek("t_refused", 1)])
    home, dead = p[2]; steps = p[3][0] | p[3][1] << 8
    ok = p[4][0] == 1 and p[5][0] == 0 and home == s.home >= l.need and dead == s.dead and abs(steps - s.steps) <= 1 and list(p[1]) == l.skills and p[0][24] == l.crabs
    report(f"{level:2} {l.name}", ok, f"home {home} of {l.crabs}, needs {l.need}, {len(s.log)} skills, {steps // 8} of {l.time} s" +
           ("" if ok else f"; the simulator: home {s.home}, dead {s.dead}, {s.steps} steps and not {steps}, dead {dead}, refused {p[5][0]}, won {p[4][0]}"))
def t_keys(name, level, keys):
    steps = begin(level) + START
    for k in keys: steps = steps + k
    p, s = yield steps + [peek("n_home", 2), peek("lv_skills", 8), peek("skills", 8)]
    l = LEVELS[level - 1]
    report(name, p[0][0] >= l.need and p[0][1] == 0, f"home {p[0][0]}, needs {l.need}, dead {p[0][1]}, skills used {sum(p[1]) - sum(p[2])}")
def t_safe(level, need=0):
    """Nobody dies, however the skill is used."""
    import random
    l = LEVELS[level - 1]; worst = 0
    for seed in range(150):
        r = random.Random(seed); s = sim.Sim(l); gap = r.choice((6, 15, 40, 100))
        while not s.over():
            if r.randrange(gap) == 0:
                can = [c for c in s.slots if c and c.state == 1]
                if can: s.give(r.choice(can), 7)
            s.step()
        worst = max(worst, s.dead)
    yield ["MENU"]
    report(f"nobody dies {level}", worst == 0, f"150 games of digging anywhere: at most {worst} dead")

def t_start():
    """A level begins with a skill it has, and with the hatch in the view."""
    s = begin(15) + START + [peek("skill", 1), peek("scroll", 2), "wait:20", "hold:Y1|#04|10", at_screen(1), "wait:3", poke("level_no", 0), SPACE, at_screen(2), "wait:12"] + START
    p, f = yield s + [peek("skill", 1), peek("scroll", 2)]
    top = p[1][0] | p[1][1] << 8; hatch = LEVELS[14].hatch[1]
    report("start, a skill it has", LEVELS[14].skills[p[0][0]] > 0 and p[2][0] == 7, f"level 15: number {p[0][0] + 1}, level 1: number {p[2][0] + 1}")
    report("start, sees the hatch", top + 34 <= hatch <= top + 180 and p[3] == bytes(2), f"level 15: the view from line {top}, crabs from {hatch}; level 1: from {p[3][0]}")

def t_next():
    """N starts the next level, though it is not open: in play, paused, before and after a level."""
    N, runs = "hold:Y5|#08|10", ["until:%X:01:2500" % SYM["phase"], "wait:30"]
    look = [peek("level_no", 1), peek("lv_crabs", 1), peek("steps", 2), peek("paused", 1), peek("sv_opened", 1), peek("n_home", 2)]
    away = "until:%X:00:500" % SYM["phase"]
    s = ["MENU", at_screen(1), "wait:3", N, "wait:30", peek("where", 1), SPACE, at_screen(2), "wait:12"] + START + ["wait:200", N, away] + runs + look      # 1 -> 2, in play
    s += ["hold:Y7|#02|10", "wait:30", peek("paused", 1), N, away] + runs + look                                      # paused -> 3
    s += ["hold:Y1|#04|10", at_screen(1), "wait:3", SPACE, at_screen(2), "wait:12", peek("level_no", 1), N] + runs + look      # before 3 -> 4
    s += [poke("seconds", 1, 0), "until:%X:02:2500" % SYM["phase"], "wait:30", peek("won", 1), N, away] + runs + look      # lost 4 -> 5
    s += [poke("level_no", 39), N, away] + runs + look                                                              # the last -> 1
    p, f = yield s
    v = [x[0] | (x[1] << 8 if len(x) > 1 else 0) for x in p]
    at = [v[1:7], v[8:14], v[15:21], v[22:28], v[28:34]]
    levels = [a[0] + 1 for a in at]
    ok = v[0] == 1 and v[7] == 1 and v[14] == 2 and v[21] == 0 and levels == [2, 3, 4, 5, 1]
    ok = ok and all(a[1] == LEVELS[a[0]].crabs and 0 < a[2] < 40 and a[3] == 0 and a[4] == 1 for a in at)
    report("N, the next level", ok, f"levels {levels}, steps {[a[2] for a in at]}, open {[a[4] for a in at]}; menu {v[0]}, paused {v[7]}, won {v[21]}")

# level 1: TAB to a crab, then space. Level 2: the same; then 5, and space at the step.
ONE = [secs(6), TAB, GIVE, secs(45)]
TWO = [secs(3), TAB, GIVE, secs(8), KEY5, GIVE, secs(45)]
if __name__ == "__main__":
    want = sys.argv[1] if len(sys.argv) > 1 else ""
    run_jobs([(f"won{i:02}", t_won(i)) for i in range(1, len(LEVELS) + 1)] + [("keys1", t_keys("keys, 1", 1, ONE)), ("keys2", t_keys("keys, 2", 2, TWO)),
              ("start", t_start()), ("next", t_next()), ("safe1", t_safe(1)), ("safe2", t_safe(2))], want)
