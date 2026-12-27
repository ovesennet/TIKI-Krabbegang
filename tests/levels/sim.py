#!/usr/bin/env python3
"""levels/sim.py - does tools/sim.py follow the real program, step for step?

Plays the tests' levels with random skills at random moments, both here and in
MAME, and compares every crab, the counters and the ground at several steps.
"""
import os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
from tiki import *
import sim
LEVELS = sim.load("testdata")
STOPS = [120, 300, 520, 800, 1150]
def play_here(level, seed, script=None):
    """One game; without a script, 22 random skills as they come."""
    r = random.Random(seed); s = sim.Sim(LEVELS[level]); s.skills = [20] * 8; seen = []
    due = sorted(r.sample(range(15, 1000), 22))
    while s.steps < STOPS[-1] and not s.over():
        while due and due[0] <= s.steps:
            due.pop(0); k = r.choice([0, 1, 2, 3, 4, 4, 4, 5, 6, 7])
            can = [c for c in s.slots if c and sim.TAKES[c.state] & ~c.has & 1 << k and not (s.log and s.log[-1][0] == s.steps)]
            if can: s.give(r.choice(can), k)
        s.step()
        if s.steps in STOPS:
            seen.append(([(c.state, c.x, c.y, c.d, c.fuse, c.has & 7) if c else None for c in s.slots], (s.home, s.dead), bytes(s.mask[:131072])))
    return s, seen
def job(level, seed):
    s, seen = play_here(level, seed)
    b = [v for a, c, k in s.log for v in (a & 255, a >> 8, c, k)] + [0, 0]
    steps = ["INTRO"] + NEXT * level + [poke("t_free", 1), poke("t_script", *b), poke("t_stop", 1, 0)] + START[:1] + \
            ["until:%X:A5:3000" % SYM["t_halted"], poke("skills", *[20] * 8)]
    stops = STOPS[:len(seen)]
    for n in stops: steps += stop_at(n) + [peek("crabs", 512), peek("n_home", 2), peek(0x4000, 16384)]
    p, _ = yield steps + [peek("t_refused", 1)]
    bad = []
    for i, n in enumerate(stops):
        there = [crab(p[i * 3], k) for k in range(32)]
        there = [(c["state"], c["x"], c["y"], c["dir"], c["fuse"], c["has"] & 7) if c["state"] else None for c in there]
        m = p[i * 3 + 2]; mask = bytes(m[a] >> b & 1 for a in range(16384) for b in range(7, -1, -1))
        if there != seen[i][0]: bad.append(f"step {n}: " + str([(k, a, b) for k, (a, b) in enumerate(zip(there, seen[i][0])) if a != b][:3]))
        if tuple(p[i * 3 + 1]) != seen[i][1]: bad.append(f"step {n}: home, dead {tuple(p[i * 3 + 1])} and not {seen[i][1]}")
        if mask != seen[i][2]: bad.append(f"step {n}: the ground differs")
        if bad: break
    report(f"level {level + 1}, game {seed}", not bad and p[-1][0] == 0, bad[0] if bad else f"the same at {len(stops)} stops, {len(s.log)} skills, {s.home} home, {s.dead} dead")
if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    run_jobs([(f"sim{l}.{k}", job(l, l * 100 + k)) for l in range(5) for k in range(n)])
