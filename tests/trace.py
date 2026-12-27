#!/usr/bin/env python3
"""trace.py - play a level with a script and print where every crab is. For
finding a level's recorded solution.

  python tests/trace.py 2 "[(20,0,0),(181,0,5)]" "[180,190,215]"

Level number, script of (step, crab, skill 0-7), and the steps to stop at.
"""
import ast, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tiki import *
level, script, stops = int(sys.argv[1]), sorted(ast.literal_eval(sys.argv[2])), ast.literal_eval(sys.argv[3])
s = play(script, 1, level); s.insert(1, poke("t_stop", 1, 0)); s += ["until:%X:A5:400" % SYM["t_halted"]]
for n in stops: s += stop_at(n) + [peek("crabs", 512), peek("n_home", 2), peek("t_refused", 1)]
p, _ = mame("trace%d" % os.getpid(), s)
for i, n in enumerate(stops):
    c = [(k, crab(p[i * 3], k)) for k in range(32)]
    print(f"{n}: home {p[i * 3 + 1][0]}, dead {p[i * 3 + 1][1]}, refused {p[i * 3 + 2][0]} | " +
          " | ".join(f"{k}:{NAMES[q['state']]} {q['x']},{q['y']}{'>' if q['dir'] > 0 else '<'}" for k, q in c if q["state"]))
