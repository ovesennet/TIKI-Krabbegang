#!/usr/bin/env python3
"""run.py - tests of the game rules, on the real program in MAME.

  python -I tests/rules/run.py [part of a job name]

Small cases place crabs on the test level, give skills at fixed steps and read
the crab records back. The level itself is won with a recorded solution and
lost in two ways, and the keys are tried in a game at normal speed.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tiki import *
CLIMB, GLIDE, POP, STOP, BUILD, BORE, MINE, DIG = range(8)
SOLUTION = [(100, 0, STOP), (190, 1, DIG), (286, 2, BUILD)]
SOLUTION2 = [(20, 0, CLIMB), (181, 0, BORE), (265, 2, MINE), (345, 2, MINE), (445, 7, STOP), (448, 2, BUILD), (485, 7, POP)]
word = lambda p: p[0] | p[1] << 8

RESULT = [peek("phase", 2), peek("n_home", 2), peek("steps", 2), peek("t_refused", 1), peek("skills", 8), "wait:20", "snap"]
over = "until:%X:02:9000" % SYM["phase"]
def block(cx0, cx1, cy0, cy1, tile=None):
    """Pokes that fill whole cells of the level with a tile, or empty them."""
    w = cx1 - cx0; t = TILE[tile] if tile else 0; m = 255 if t and FLAGS[t] & 1 else 0
    return [x for cy in range(cy0, cy1) for x in
            ["poke:%X:%s" % (0xA800 + cy * 32 + cx0, bytes([t] * w).hex())] +
            ["poke:%X:%s" % (0x4000 + (cy * 8 + j) * 32 + cx0, bytes([m] * w).hex()) for j in range(8)]]
def built(blocks, crabs, script, stops, more=()):
    """case() on the open sand floor at line 432 (cells 0-25, 100 free lines above
    it), with blocks put there while the game is halted."""
    s = case(crabs, script, stops, more)
    return s[:1] + [poke("t_cmd", 1), poke("t_halted", 0), poke("t_stop", 1, 0), "until:%X:A5:3000" % SYM["t_halted"]] + blocks + s[2:]
def case(crabs, script, stops, more=()):
    """The crabs named, the rest far away at the left edge; peeks at each stop."""
    rest = [(0, 487, -1)] * (32 - len(crabs))
    b = [v for s, c, k in sorted(script) for v in (s & 255, s >> 8, c, k)] + [0, 0]
    s = [poke("t_free", 3), "wait:20", poke("skills", *[20] * 8), poke("t_script", *b), *more,
         poke("t_table", *[v for c in list(crabs) + rest for v in (c[0], c[1] & 255, c[1] >> 8, c[2])]), poke("t_cmd", 1)]
    for n in stops: s += stop_at(n) + [peek("crabs", 512), peek(0x4000, 16384)]
    return s + [peek("t_refused", 1), peek("skills", 8), peek("n_dead", 1)]
def solid(mask, x, y): return mask[y * 32 + (x >> 3)] >> (7 - (x & 7)) & 1
def says(c): return f"{NAMES[c['state']]} at {c['x']},{c['y']}"

def job_fall():
    # over sand (line 183) with nothing between: 64 lines is safe, 66 is not
    p, _ = yield case([(20, 119, 1), (24, 117, 1)], [], [14, 30])
    a, b = crab(p[0], 0), crab(p[0], 1)
    report("fall, 64 lines", a["state"] == 1 and a["fell"] == 64, f"fell {a['fell']}, {says(a)}")
    report("fall, 66 lines", b["state"] == SPLAT and b["fell"] == 66, f"fell {b['fell']}, {says(b)}")
    report("fall, dead one is gone", crab(p[2], 1)["state"] == 0 and p[-1][0] == 1, f"{p[-1][0]} dead")
def job_stop():
    # crab 0 stops; 1 comes from the left, 2 from the right, 3 passes 56 lines above
    p, _ = yield case([(40, 183, 1), (30, 183, 1), (50, 183, -1), (30, 63, 1)], [(2, 0, STOP)], [2, 30])
    c = [crab(p[2], i) for i in range(4)]
    report("stop, stands", c[0]["state"] == 3 and c[0]["x"] == crab(p[0], 0)["x"], says(c[0]))
    report("stop, turns both sides", c[1]["dir"] == -1 and c[1]["x"] < 40 and c[2]["dir"] == 1 and c[2]["x"] > 40,
           f"from the left now at {c[1]['x']}, from the right at {c[2]['x']}")
    report("stop, other ledges pass", c[3]["dir"] == 1 and c[3]["x"] > 50, says(c[3]))
def job_dig():
    p, _ = yield case([(40, 183, 1), (80, 183, 1)], [(3, 0, DIG)], [3, 20, 60, 72])
    a = crab(p[0], 0); x = a["x"]; m = p[5]
    hole = all(not solid(m, x * 2 + i, y) for i in range(8) for y in range(184, 208))
    edge = sum(solid(m, x * 2 + i, y) for i in (-1, 8) for y in range(186, 200))
    report("dig, at work", crab(p[2], 0)["state"] == 4, says(crab(p[2], 0)))
    report("dig, hole 8 wide and no more", hole and edge == 28, f"open {hole}, {edge} of 28 edge pixels left")
    report("dig, through and falls", crab(p[4], 0)["state"] in (1, 2) and crab(p[4], 0)["y"] > 207, says(crab(p[4], 0)))
def job_build():
    p, _ = yield case([(20, 183, 1), (60, 183, -1)], [(2, 0, BUILD), (2, 1, BUILD)], [2, 74, 78, 90])
    for i, d in ((0, 1), (1, -1)):
        a, b = crab(p[0], i), crab(p[2], i); m = p[3]
        report(f"build, 12 planks to the {'right' if d > 0 else 'left'}",
               b["state"] == 6 and b["x"] == a["x"] + 24 * d and b["y"] == a["y"] - 24, f"from {says(a)} to {says(b)}")
        up = all(solid(m, a["x"] * 2 + 4 + d * (4 * n + 2), 183 - 2 * n - j) for n in range(12) for j in (0, 1))
        report("build, planks are ground", up, "all 12" if up else "gaps")
        report("build, then walks off", crab(p[6], i)["state"] in (1, 2), says(crab(p[6], i)))
def job_build2():
    # into the wall on line 304, 16 lines high; and up under the ledge at 88-232
    p, snaps = yield case([(66, 303, 1), (84, 303, 1), (60, 183, 1)], [(2, 0, BUILD), (2, 1, BUILD), (2, 2, BUILD)],
                          [40, 80, 100])
    a, b = crab(p[4], 0), crab(p[2], 1)
    report("build, over the wall", a["y"] == 287 and a["x"] > 88, says(a))
    report("build, too near: turns back", b["dir"] == -1 and b["y"] >= 297, says(b))
def job_swap():
    # a walker follows a digger's hole; Stop crab falls when the ground goes; refusals
    p, _ = yield case([(40, 183, 1), (41, 183, 1), (60, 150, 1), (70, 183, 1)],
        [(2, 0, STOP), (3, 1, DIG), (3, 2, DIG), (4, 0, DIG), (6, 3, BUILD), (20, 3, DIG)], [2, 30, 75])
    a, d = crab(p[4], 0), crab(p[2], 3)
    report("stop, falls when undermined", a["state"] in (1, 2) and a["y"] > 190, says(a))
    report("skills, builder becomes digger", d["state"] == 4, says(d))
    report("skills, refused in the air and to Stop", p[6][0] == 2, f"{p[6][0]} refused")
    report("skills, counted", list(p[7])[3:] == [19, 19, 20, 20, 18], str(list(p[7])))
def job_climb():
    wall = block(12, 15, 48, 54, "sand") + block(20, 23, 48, 54, "sand") + block(19, 20, 48, 49, "sand")
    p, _ = yield built(wall, [(36, 431, 1), (30, 431, 1), (66, 431, 1)], [(2, 0, CLIMB), (2, 2, CLIMB)], [20, 38, 60, 90])
    a = [crab(p[i], 0) for i in (0, 2, 4)]; b, c = crab(p[2], 1), [crab(p[i], 2) for i in (0, 2, 4)]
    report("climb, up the wall", a[0]["state"] == CLIMB_ and 383 < a[0]["y"] < 431 and a[1]["y"] == 383, f"{says(a[0])}, {says(a[1])}")
    report("climb, down again and on", a[2]["y"] == 431 and a[2]["x"] > 58, says(a[2]))
    report("climb, without it: turns back", b["dir"] == -1 and b["y"] == 431, says(b))
    report("climb, falls off an overhang", c[0]["state"] == CLIMB_ and c[1]["dir"] == -1 and c[1]["fell"] > 0 , " / ".join(map(says, c)))
def job_glide():
    p, _ = yield built([], [(40, 332, 1), (50, 332, 1), (60, 332, 1)], [(2, 0, GLIDE), (2, 2, CLIMB), (3, 2, GLIDE)], [12, 18, 45])
    a, b, c = crab(p[4], 0), crab(p[2], 1), crab(p[4], 2)
    report("glide, 99 lines", a["state"] == WALK and a["y"] == 431, says(a)); report("glide, without it", b["state"] in (0, SPLAT), says(b))
    report("glide, and climber", c["state"] == WALK and c["has"] == 3, f"{says(c)}, has {c['has']}")
def job_pop():
    # 0 stops, then bursts; 1 is held by it and gets free; steel under its right half
    p, _ = yield built(block(13, 15, 54, 55, "steel"), [(48, 431, 1), (36, 431, 1)], [(2, 0, STOP), (4, 0, POP), (5, 0, POP), (6, 0, BUILD)], [3, 38, 43, 47, 56, 75])
    a = [crab(p[i], 0) for i in range(0, 12, 2)]; b = [crab(p[i], 1) for i in range(0, 12, 2)]; m, x = p[7], a[0]["x"] * 2
    report("pop, five seconds", a[1]["state"] == STOP_ and a[1]["fuse"] > 0 and a[2]["state"] == STOP_ and a[3]["state"] == BURST, f"{says(a[1])}, {a[1]['fuse']} steps left, then {says(a[3])}")
    report("pop, only once, and no other work", p[12][0] == 2, f"{p[12][0]} refused")
    hole = [sum(not solid(m, x + i, y) for y in range(432, 442)) for i in range(-6, 14)]
    report("pop, hole", hole[4] >= 3 and max(hole) <= 8 and hole[0] == hole[-1] == 0, f"depths {hole}")
    st = all(solid(m, i, y) for i in range(104, 120) for y in range(432, 440)); report("pop, steel stays", st, "whole" if st else "holed")
    report("pop, then gone, others live", a[5]["state"] == 0 and p[-1][0] == 1 and b[5]["state"] == WALK, f"{p[-1][0]} dead, {says(b[5])}")
def job_last(name, keys, pops, hatch):
    """Only two Stop crabs are left. The keys come after the crabs' step, and the
    level must wait for the bursts."""
    s = scene([(40, 183, 1), (41, 183, 1)], 2) + [poke_at("crabs", 16 * i, 0) for i in range(2, 32)] + [poke_at("crabs", 16 * i, STOP_) for i in range(2)]
    s += [poke("n_out", 2), poke("to_go", hatch), poke("hatch_wait", 200), poke("n_home", 0, 0), poke("skills", 0, 0, pops, 0, 0, 0, 0, 0), poke("skill", POP), poke("n_stops", 1),
          poke("cur_wx", 39), poke("cur_wy", 173, 0), poke("cur_x", 39), poke("cur_v", 189), poke("t_free", 0), poke("t_stop", 0, 0), poke("t_halted", 0), "wait:40", peek("phase", 1), peek("n_stops", 1)]
    s += keys + ["wait:20", peek("phase", 1), peek("n_fuse", 1), peek("skills", 8), "wait:400", peek("crabs", 32), peek("n_dead", 1), peek("phase", 1)]
    p, _ = yield s
    a, b, left = crab(p[5], 0), crab(p[5], 1), p[7][0]; ready = p[0][0] == 1 and p[1][0] == 2 and p[4][POP] == 0
    ok = ready and p[2][0] == 1 and p[3][0] == (2 if hatch else 1) and a["state"] == 0 and p[6][0] == (2 if hatch else 1)
    if not hatch: ok = ok and left == 1 and b["state"] == WALK          # the burst has freed the other
    report(name, ok, f"phase {p[2][0]} and {p[3][0]} burning at once; then {p[6][0]} dead, the other {says(b)}")
def job_door():
    """Down on the very place of the door, both ways."""
    s = []
    for d in (1, -1): s += scene([(109, 267, d)], 8) + [peek("crabs", 16), peek("n_home", 1), poke("n_home", 0), poke("t_halted", 0)]
    p, _ = yield s
    report("door, falls on it", all(crab(p[i], 0)["state"] == HOME and p[i + 1][0] == 1 for i in (0, 2)), f"{says(crab(p[0], 0))}, {says(crab(p[2], 0))}")
def job_door2(name, blocks, start, script, door, stop):
    """... or up to it, by climbing or building."""
    p, _ = yield built(blocks, [start], script, [stop], [poke("lv_door_x", door[0], door[1] & 255, door[1] >> 8), poke("n_home", 0)]) + [peek("n_home", 1)]
    report(name, p[-1][0] == 1, f"{p[-1][0]} home, {says(crab(p[0], 0))}")
def job_bore():
    wall = (block(12, 15, 50, 54, "sand") + block(20, 22, 50, 54, "steel") +       # through one, not the other
            block(4, 6, 46, 49, "right") + block(0, 11, 49, 50, "sand") + block(8, 10, 46, 49, "left"))
    p, _ = yield built(wall, [(42, 431, 1), (74, 431, 1), (10, 391, 1), (28, 391, 1)],
        [(4, 0, BORE), (3, 1, BORE), (4, 2, BORE), (2, 3, BORE)], [12, 24, 60, 75])
    a = [crab(p[i], 0) for i in (0, 2, 4, 6)]; b, c, d = crab(p[2], 1), [crab(p[i], 2) for i in (2, 4, 6)], crab(p[2], 3); m = p[7]
    report("bore, at work", a[1]["state"] == BORE_ and a[1]["y"] == 431, says(a[1]))
    report("bore, out on the other side", a[3]["state"] == WALK and a[3]["y"] == 431 and a[3]["x"] > 56, says(a[3]))
    t = [y for y in range(400, 432) if not solid(m, 108, y)]; report("bore, 10 lines high", t == list(range(422, 432)), f"{t[0]}-{t[-1]}" if t else "no tunnel")
    k = all(solid(p[7], x, y) for x in range(160, 176) for y in range(400, 432)); report("bore, steel stops it", k and b["dir"] == -1, says(b))
    report("bore, one-way wall, right way", not any(solid(p[7], x, y) for x in range(32, 48) for y in range(382, 392)), " / ".join(map(says, c)))
    k = all(solid(p[7], x, y) for x in range(64, 80) for y in range(368, 392)); report("bore, one-way wall, wrong way", k and d["dir"] == -1, says(d))
def job_mine():
    p, _ = yield built(block(22, 24, 55, 56, "steel"), [(20, 431, 1), (90, 431, -1), (80, 431, 1), (24, 431, -1)],
        [(3, 0, MINE), (3, 1, MINE), (3, 2, MINE)], [4, 20, 30, 60, 90])
    a, b = [[crab(p[i], n) for i in (0, 2, 6)] for n in (0, 1)]; c, m = crab(p[4], 2), p[3]
    slope = [(q[1]["x"] - q[0]["x"], q[1]["y"] - q[0]["y"]) for q in (a, b)]
    report("mine, 45 degrees both ways", slope[0][1] == 2 * slope[0][0] > 0 and slope[1][1] == -2 * slope[1][0] > 0, str(slope))
    report("mine, through and falls", a[2]["y"] > 455 and b[2]["y"] > 455, f"{says(a[2])}, {says(b[2])}")
    f = crab(p[8], 3); report("mine, others walk down it", f["y"] > 455, says(f))
    k = all(solid(p[9], x, y) for x in range(176, 192) for y in range(440, 448)); report("mine, steel stops it", k and c["state"] != MINE_ and c["y"] < 440, says(c))
def job_steel():
    p, _ = yield built(block(6, 9, 54, 55, "steel") + block(14, 16, 54, 55, "left") + block(20, 21, 55, 56, "steel"), [(26, 431, 1), (56, 431, 1), (80, 431, 1)],
        [(2, 0, DIG), (2, 1, DIG), (2, 2, DIG)], [8, 30])
    q = [crab(p[0], 0), crab(p[0], 1), crab(p[2], 2)]
    report("dig, not steel or one-way walls", q[0]["y"] == q[1]["y"] == 431 and q[0]["state"] == q[1]["state"] == WALK, f"{says(q[0])}, {says(q[1])}")
    report("dig, down to the steel", q[2]["y"] in range(437, 440) and all(solid(p[3], x, y) for x in range(160, 168) for y in range(440, 448)), says(q[2]))
def job_water():
    pool = block(10, 14, 54, 56, "water")
    p, snaps = yield built(pool, [(34, 431, 1), (60, 431, -1), (90, 431, -1)], [(3, 1, BUILD), (38, 2, STOP)], [4, 9, 40, 100], [poke("scroll", 40, 1)]) + STATE
    a, b = [crab(p[i], 0) for i in (0, 2, 4)], crab(p[6], 1)
    report("water, drowns", a[1]["state"] == DROWN and a[1]["y"] == 433 and a[2]["state"] == 0 and p[-NS-1][0] >= 1, f"{says(a[1])}, {p[-NS-1][0]} dead")
    report("water, a ramp over it", b["state"] in (1, 6) and b["x"] < 40, says(b))
def job_trap():
    s = case([(76, 151, -1), (82, 151, -1), (90, 151, -1)], [], [7, 13, 18, 30])
    p, snaps = yield ["INTRO"] + NEXT + START + s[:-3] + STATE + s[-3:]
    q = [[NAMES[crab(p[i], n)["state"]] for n in range(3)] for i in (0, 2, 4, 6)]
    report("trap, takes the first", q[0][0] == "-", str(q[0])); report("trap, shut: the next one passes", q[1][1] == q[2][1] == "walk" and crab(p[2], 1)["x"] < 72, says(crab(p[2], 1)))
    report("trap, open again: takes the third", q[2][2] == "walk" and q[3][2] == "-", f"{q[2][2]}, then {q[3][2]}")
    exact("trap, picture", p[8:8 + NS], snaps[-1])
def job_win2():
    """Level 2 with its recorded solution; pictures of each new kind of work."""
    s = play(SOLUTION2, level=2)
    shots = ((52, 0, "climbing"), (195, 0, "boring"), (290, 0, "mining"), (365, 0, "mining rock"), (460, 8, "building, falling"), (515, 8, "countdown"), (527, 8, "burst"))
    for n, lock, _ in shots: s += [poke("lock", lock)] + stop_at(n) + STATE
    p, snaps = yield s + [poke("t_stop", 0, 0), poke("t_halted", 0), over] + RESULT
    for i, (n, _, what) in enumerate(shots): exact(f"win 2, {what}", p[i * NS:i * NS + NS], snaps[i])
    q = p[len(shots) * NS:]
    report("win 2", q[0][1] == 1 and q[1][0] == 9 and q[3][0] == 0, f"{q[1][0]} home, {q[1][1]} dead, {q[3][0]} refused, {word(q[2])} steps")
def job_set(level, solution, shots, home):
    """The same layouts in the other tile sets: exact pictures, and the solution wins."""
    s = play(solution, level=level)
    for n, lock in shots: s += [poke("lock", lock)] + stop_at(n) + STATE
    p, snaps = yield s + [poke("t_stop", 0, 0), poke("t_halted", 0), over] + RESULT
    for i, (n, _) in enumerate(shots): exact(f"tile set {p[i * NS + 7][0]}, step {n}", p[i * NS:i * NS + NS], snaps[i])
    q = p[len(shots) * NS:]; report(f"level {level}", q[0][1] == 1 and q[1][0] == home and q[3][0] == 0, f"{q[1][0]} home, {q[1][1]} dead")
def job_splash(level):
    """Into the pool: the splash has the pool's colour, and colour 7 glows in its four steps."""
    s = ["INTRO"] + NEXT * (level - 1) + START + [poke("t_free", 3), "wait:50", poke("scroll", 120, 0)]
    stops = (2, 4, 5, 6, 7, 8, 9, 12, 16)
    for n in stops: s += [poke("t_halted", 0)] + scene([(42, 252, 1), (46, 246, -1), (50, 240, 1)], n) + STATE
    p, snaps = yield s; seen, glow = set(), set()
    for i, n in enumerate(stops):
        q = p[i * NS:i * NS + NS]; exact(f"splash, set {level}, step {n}", q, snaps[i]); seen |= {crab(q[0], c)["state"] for c in range(3)}
        glow.add((n // 4 % 4, q[8][0]))
    want = LOOKS[level][2]; report(f"splash, set {level}", DROWN in seen and all(want[a] == b for a, b in glow) and len(glow) == 4, f"drowned, colour 7 was {sorted({hex(b) for _, b in glow})}")
def job_all():
    """S twice, with the real key."""
    S = ["hold:Y3|#04|6", "wait:14"]
    s = play(free=0) + ["wait:700"] + S + [peek("asking", 1), "wait:10", "snap", "wait:230", peek("asking", 1), peek("n_fuse", 1), "snap"]
    s += S + S + ["wait:10", peek("n_fuse", 1), peek("n_out", 1), peek("to_go", 1), "wait:100", "snap", over] + RESULT
    p, snaps = yield s
    a, b, c = (screen(f) for f in snaps[:3]); top = lambda f: sum(px == RGB[8] for r in f[212:220] for px in r[60:200])
    report("smell alle, asks first", p[0][0] > 0 and top(a) > 100 and p[2][0] == 0, f"{top(a)} yellow pixels")
    report("smell alle, forgets the question", p[1][0] == 0 and top(b) == 0, f"{top(b)} yellow pixels")
    report("smell alle, S twice", p[4][0] >= p[3][0] >= p[4][0] - 2 > 1 and p[5][0] == 0, f"{p[3][0]} of {p[4][0]} burning, {p[5][0]} in the hatch")
    report("smell alle, ends the level", p[6] == bytes((2, 0)) and p[7][1] >= p[4][0], f"{p[7][1]} dead, {p[7][0]} home")
def job_levels():
    """The keys that choose a level, and on to the next one after a win."""
    s = play(SOLUTION); at = s.index(poke("t_free", 1))
    L, R = "hold:Y8|#08|8", "hold:Y12|#02|8"; no = [peek("level_no", 1), peek("lv_crabs", 1)]
    s[at:at] = no + [R, "wait:40"] + no + NEXT + [poke("sv_opened", 2), R, "wait:40"] + no + ["snap", L, "wait:40", at_screen(2), "wait:12"] + no
    p, snaps = yield s + [over, "wait:40", "snap", "hold:Y1|#10|8", "wait:20", at_screen(2)] + no + ["snap"]
    report("levels, arrows choose, not a locked one", [p[i][0] for i in (0, 2, 4, 6)] == [0, 0, 1, 0] and p[5][0] == 10 and p[7][0] == 20, str([p[i][0] + 1 for i in (0, 2, 4, 6)]))
    report("levels, on after a win", p[8][0] == 1 and p[9][0] == 10, f"level {p[8][0] + 1}")
def job_win():
    s = play(SOLUTION)
    for n, down in ((120, 0), (215, 0), (228, 1), (330, 0), (420, 0)):     # pictures on the way
        s += [poke("t_scroll", down)] + stop_at(n) + STATE
    p, snaps = yield s + [poke("t_stop", 0, 0), poke("t_halted", 0), over] + RESULT
    for i in range(5): report(f"win, crabs in picture {i + 1}", exact(f"win, picture {i + 1}", p[i * NS:i * NS + NS], snaps[i]) >= 5, "at least 5")
    q = p[5 * NS:]
    report("win", q[0][1] == 1 and q[1][0] == 19 and q[3][0] == 0, f"{q[1][0]} home, {q[1][1]} dead, {word(q[2])} steps")
def job_lose():
    p, _ = yield play() + [over] + RESULT
    report("lose, no skills", p[0] == bytes((2, 0)) and p[1][0] == 0, f"{p[1][0]} home, {p[1][1]} dead, {word(p[2])} steps")
def job_time():
    p, _ = yield play(SOLUTION[:1]) + stop_at(400) + [poke("seconds", 2, 0), poke("t_stop", 0, 0), poke("t_halted", 0), over] + RESULT
    report("lose, time is up", p[0] == bytes((2, 0)) and 408 <= word(p[2]) <= 418, f"at step {word(p[2])}, {p[1][0]} home")
def job_again():
    """A second game must start from an untouched level."""
    # halted at step 5: in a running game, video RAM may be switched in over the mask
    halted = ["until:%X:A5:400" % SYM["t_halted"], peek(0xA800, 2048), peek(0x4000, 16384), poke("t_halted", 0)]
    first = play(SOLUTION); first.insert(1, poke("t_stop", 5, 0))
    p, _ = yield first + halted + [over, "wait:30", poke("more", 0), "hold:Y1|#10|8", "wait:20", at_screen(2), "wait:12"] + START + halted + [over] + RESULT
    report("again, level restored", p[0] == p[2] and p[1] == p[3],
           f"{sum(a != b for a, b in zip(p[0] + p[1], p[2] + p[3]))} bytes differ from the first game")
    report("again, same game", p[4] == bytes((2, 1)) and p[5][0] == 19, f"{p[5][0]} home")
def job_rate():
    """Steps between crabs at the lowest and highest rate."""
    s = play(); s.insert(1, poke("t_stop", 1, 0)); s += ["until:%X:A5:400" % SYM["t_halted"]]
    for r in (1, 99):
        s += [poke("rate", r), poke("to_go", 20), poke("hatch_wait", 1)]
        s += [x for n in range(1, 34) for x in stop_at(n + 1 + (r == 99) * 40) + [peek("to_go", 1)]]
    p, _ = yield s
    for i, (r, want) in enumerate(((1, 27), (99, 3))):
        g = [x[0] for x in p[i * 33:i * 33 + 33]]; at = [n for n in range(1, 33) if g[n] < g[n - 1]]
        at = [0] + at if g[0] == 19 else at
        gaps = {b - a for a, b in zip(at, at[1:])}
        report(f"rate {r}", gaps == {want}, f"a crab every {sorted(gaps)} steps")
def job_keys():
    """At normal speed with the real keys."""
    K = lambda k, n=6: [f"hold:{k}|{n}", f"wait:{n + 8}"]
    where = [peek("cur_wx", 3), peek("skill", 1), peek("rate", 1), peek("scroll", 2)]
    s = ["wait:20"] + where + K("Y12|#02", 40) + where + K("Y8|#08", 40) + K("Y9|#80", 60) + where + K("Y9|#10", 80) + where
    s += K("Y4|#01") + where + K("Y7|#10", 30) + where + K("Y7|#08", 90) + where
    # wait with the cursor on the first ledge until a crab passes, then stop it
    s += [poke("cur_wx", 50), poke("cur_wy", 52, 0), "wait:10"]
    for _ in range(12): s += K("Y1|#10", 4) + ["wait:14"]
    s += [peek("crabs", 512), peek("skills", 8), "snap", "wait:100"]
    s += K("Y4|#02") + ["wait:80", peek("skills", 8), peek("steps", 2)] + K("Y1|#04") + ["wait:60", peek("where", 1)]
    p, snaps = yield ["INTRO"] + START + s
    w = [p[i * 4:i * 4 + 4] for i in range(7)]; pos = lambda q: (q[0][0], word(q[0][1:]))
    report("keys, right", pos(w[1])[0] > pos(w[0])[0] and pos(w[1])[1] == pos(w[0])[1], f"{pos(w[0])} to {pos(w[1])}")
    report("keys, down scrolls", word(w[2][3]) > 0 and pos(w[2])[1] > 150, f"{pos(w[2])}, view at {word(w[2][3])}")
    report("keys, up", word(w[3][3]) == 0 and pos(w[3])[1] < 60, f"{pos(w[3])}, view at {word(w[3][3])}")
    report("keys, 4 selects Stop", w[4][1][0] == 3, f"skill {w[4][1][0]}")
    report("keys, + and -", w[5][2][0] > 40 and w[6][2][0] == 40, f"rate {w[5][2][0]}, then no lower than {w[6][2][0]}")
    n = sum(p[28][i * 16] == 3 for i in range(32))
    report("keys, space gives", n >= 1 and p[29][3] == 3 - n, f"{n} Stop crabs, {p[29][3]} left")
    report("keys, R starts again", p[30][3] == 3 and word(p[31]) < 40, f"step {word(p[31])}")
    report("keys, BRYT", p[32][0] == 1, "back at the menu")
def job_tab():
    """TAB on halted steps' ends: only crabs that can take the skill, in turn."""
    crabs = [(20, 183, 1), (60, 150, 1), (40, 183, 1), (100, 119, -1)]
    tab = ["hold:Y11|#08|6", "wait:14"]
    s = case(crabs, [], [8])[:-3] + [poke("skill", DIG), poke("t_free", 2), poke("t_stop", 0, 0), poke("t_halted", 0), "wait:10"]
    look = [peek("lock", 1), peek("cur_wx", 3), peek("crabs", 512)]
    s += tab + look + ["wait:50"] + look + tab + look + tab + look + tab + look
    # give it Dig with space, then let go with an arrow
    s += ["hold:Y1|#10|6", "wait:14"] + look + ["hold:Y12|#02|6", "wait:30"] + look
    p, _ = yield s
    p = p[2:]; L = [(p[i * 3][0], p[i * 3 + 1], p[i * 3 + 2]) for i in range(7)]
    def on(l):
        c = crab(l[2], l[0] - 1); return abs(c["x"] - 1 - l[1][0]) <= 1 and abs(c["y"] - 10 - word(l[1][1:])) <= 2
    report("tab, finds a crab", L[0][0] > 0 and on(L[0]), f"crab {L[0][0] - 1}")
    report("tab, follows it", L[1][0] == L[0][0] and on(L[1]) and L[1][1] != L[0][1], f"from {L[0][1][0]} to {L[1][1][0]}")
    seen = [l[0] - 1 for l in (L[0], L[2], L[3], L[4])]
    report("tab, goes round", len(set(seen)) == 4 and all(on(l) for l in L[:5]), f"crabs {seen}")
    c = crab(L[5][2], L[4][0] - 1); report("tab, space gives to it", c["state"] == 4, says(c))
    report("tab, an arrow lets go", L[6][0] == 0, f"lock {L[6][0]}")
def job_tab2():
    """TAB to a crab far below: the view jumps, then follows it down."""
    crabs = [(20, 420, 1)]
    s = case(crabs, [], [2])[:-3] + [poke("n_out", 1)] + [poke_at("crabs", 16 * i, 0) for i in range(1, 32)]
    s += [poke("skill", STOP), poke("t_free", 2), poke("t_stop", 0, 0), poke("t_halted", 0), "wait:6",
          "hold:Y11|#08|6", "wait:60"] + stop_at(24) + ["wait:3"] + STATE + [peek("lock", 1), peek("cur_wy", 2)]
    p, snaps = yield s
    q = p[2:]; c = crab(q[0], 0)
    exact("tab, picture after the jump", q[:NS], snaps[-1])
    report("tab, view jumped", q[NS][0] == 1 and abs(c["y"] - word(q[1]) - 104) < 60, f"crab at {c['y']}, view at {word(q[1])}")
def job_follow():
    """The cursor follows a falling crab over several ledges; the view keeps up."""
    s = play(free=0); s += ["wait:140", poke("skill", DIG), "hold:Y11|#08|6"]
    for _ in range(26): s += ["wait:50", peek("lock", 1), peek("cur_v", 1), peek("scroll", 2)]
    p, _ = yield s
    L = [(p[i][0], p[i + 1][0], word(p[i + 2])) for i in range(0, len(p), 3)]; held = [l for l in L if l[0]]
    report("follow, stays in the view", len(held) > 8 and all(16 <= v < 216 for _, v, _ in held) and max(x[2] for x in held) > 40,
           f"{len(held)} looks, lines {min(l[1] for l in held) - 16}-{max(l[1] for l in held) - 16}, view down to {max(x[2] for x in held)}")
def job_pause():
    P = ["hold:Y7|#02|6", "wait:20"]; now = [peek("steps", 2), peek("seconds", 2)]
    s = play(free=0) + ["wait:200"] + P + now + ["snap", "hold:Y11|#08|6", "wait:12", "hold:Y4|#01|6", "wait:12", "hold:Y1|#10|6",
        "wait:60"] + now + [peek("crabs", 512), "hold:Y9|#80|40", "wait:60", peek("cur_wy", 2)] + now + P + ["wait:80"] + now + ["snap"]
    s += P + ["hold:Y4|#02|6", "wait:110", peek("steps", 2), peek("paused", 1)] + P + ["hold:Y1|#04|6", "wait:60", peek("where", 1)]
    p, snaps = yield s
    st = [word(p[i]) for i in (0, 2, 6, 8)]; sec = [word(p[i]) for i in (1, 3, 7, 9)]
    report("pause, stands still", st[0] == st[1] == st[2] and sec[0] == sec[2], f"steps {st[:3]}")
    report("pause, skills can be given", any(p[4][i * 16] == 3 for i in range(32)), "Stop given")
    report("pause, goes on", 8 <= st[3] - st[2] <= 20, f"{st[3] - st[2]} steps in 2 s")
    a, b = (screen(f)[212:220] for f in snaps[:2]); yellow = [sum(px == RGB[8] for r in q for px in r[150:200]) for q in (a, b)]
    report("pause, panel says so", yellow[0] > 40 and yellow[1] == 0, f"{yellow} yellow pixels")
    report("pause, R starts again", word(p[-3]) < 30 and p[-2][0] == 0, f"step {word(p[-3])}, running")
    report("pause, BRYT quits", p[-1][0] == 1, "back at the menu")
def job_help():
    """H stops the game, shows the keys, and leaves everything as it was."""
    H, P = "hold:Y5|#04|6", "hold:Y7|#02|6"; now = [peek("steps", 2), peek("seconds", 2), peek("paused", 1), peek("scroll", 2)]
    s = play(SOLUTION, 0) + ["wait:900", "hold:Y9|#80|60", "wait:90"] + [H, "wait:40"] + now + ["snap", "wait:400"] + now
    s += [H, "wait:100"] + now                                          # closed: goes on
    s += stop_at(190) + ["wait:3"] + STATE + [poke("t_stop", 0, 0), poke("t_halted", 0), "wait:10"]
    s += [P, "wait:20", "hold:Y7|#80|6", "wait:40"] + now               # HJELP while paused
    s += ["hold:Y1|#04|6", "wait:60"] + now + ["snap"]                  # BRYT closes help only
    s += [P, "wait:100"] + now
    p, snaps = yield s
    a, b, c = (p[i * 4:i * 4 + 4] for i in range(3)); q = p[12:12 + NS]
    d, e, f = (p[12 + NS + i * 4:16 + NS + i * 4] for i in range(3)); st = [word(x[0]) for x in (a, b, c, d, e, f)]
    report("help, game stands still", a == b and st[0] > 100, f"step {st[0]} and {st[1]} after 8 s")
    scr = screen(snaps[0]); report("help, on the screen", all(r.count(RGB[12]) > 100 for r in scr) and not any(RGB[14] in r for r in scr[24:]), "all black, with text")
    report("help, H closes it", 10 <= st[2] - st[1] <= 18 and word(c[3]) == word(a[3]) > 0, f"{st[2] - st[1]} steps on, view still at {word(c[3])}")
    exact("help, picture afterwards", q, snaps[1])
    report("help, while paused", d[2][0] == e[2][0] == 1 and st[3] == st[4] and RGB[3] in sum(screen(snaps[2])[:208], []), f"step {st[4]}, still paused")
    report("help, then play on", 10 <= st[5] - st[4] <= 18, f"{st[5] - st[4]} steps")
def job_fast():
    s = play(SOLUTION, 0) + ["wait:20", "hold:Y4|#04|200", "wait:100", peek("steps", 2), "wait:100", peek("steps", 2), "wait:20", peek("steps", 2),
        "wait:100", peek("steps", 2)]
    p, _ = yield s
    n = [word(q) for q in p]
    report("fast, while held", n[1] - n[0] >= 40 and 14 <= n[3] - n[2] <= 18, f"{(n[1] - n[0]) / 2:.0f} steps/s, then {(n[3] - n[2]) / 2:.0f}")
def job_fast3():
    """+ and - must keep up with fast forward: nearly as much for each step as at normal speed.
    A tap changes the rate as little as ever, and both ends are reached exactly."""
    PLUS, MINUS = "Y7|#10", "Y7|#08"; now = [peek("rate", 1), peek("steps", 2)]
    def held(fast): return [poke("t_fast", fast), poke("rate", 40), "wait:20"] + now + [f"hold:{PLUS}|40", "wait:40"] + now + ["wait:10"]
    s = play(SOLUTION, 0) + ["wait:20", poke("lv_rate", 40)] + held(0) + held(1)
    s += [poke("rate", 60), "wait:5", f"hold:{PLUS}|4", "wait:12"] + now + [f"hold:{PLUS}|90", "wait:95"] + now + [f"hold:{MINUS}|90", "wait:95"] + now
    p, _ = yield s
    q = [(p[i][0], word(p[i + 1])) for i in range(0, len(p), 2)]; n, f = ((b[0] - a[0], b[1] - a[1]) for a, b in (q[:2], q[2:4]))
    report("fast, + keeps up", n[0] / n[1] * .6 <= f[0] / f[1] <= n[0] / n[1] * 1.5, f"{n[0]} up in {n[1]} steps, in fast forward {f[0]} in {f[1]}")
    report("fast, a tap of +", 1 <= q[4][0] - 60 <= 2, f"from 60 to {q[4][0]}")
    report("fast, + and - to the ends", q[5][0] == 99 and q[6][0] == 40, f"up to {q[5][0]}, down to {q[6][0]}")
def job_fast2():
    """Fast forward must play the same game, and draw it exactly."""
    s = play(SOLUTION); s.insert(1, poke("t_fast", 1))
    for n, down in ((60, 0), (120, 0), (216, 0), (250, 1), (330, 0), (420, 0)): s += [poke("t_scroll", down)] + stop_at(n) + STATE
    p, snaps = yield s + [poke("t_stop", 0, 0), poke("t_halted", 0), over] + RESULT
    for i in range(6): exact(f"fast, picture {i + 1}", p[i * NS:i * NS + NS], snaps[i])
    q = p[6 * NS:]; report("fast, same result", q[0][1] == 1 and q[1][0] == 19, f"{q[1][0]} home in {word(q[2])} steps")
def job_hands():
    """Win with nothing but key presses, TAB for every crab. A step is 6.33 frames
    (with TIKI_TICK=125 a little less: the constant is 62, not 62.5)."""
    keys, at = [], 0
    def press(step, k):
        nonlocal at
        f = round(step * 6.33 * (62 / 62.5 if FAST else 1)); keys.extend([f"wait:{f - at}", f"hold:{k}|5"]); at = f
    TAB, SPACE = "Y11|#08", "Y1|#10"
    for step, k in ((14, "Y4|#01"), (17, TAB), (101, SPACE), (110, "Y6|#01"), (114, TAB), (190, SPACE),
                    (230, "Y4|#10"), (236, TAB), (361, SPACE), (375, "F")):
        if k == "F": keys += ["wait:80", "hold:Y4|#04|1500"]
        else: press(step, k)
    p, snaps = yield ["INTRO"] + START + keys + [over] + RESULT
    report("hands, won by keyboard alone", p[0] == bytes((2, 1)), f"{p[1][0]} home, skills left {list(p[4])[3:]}, {word(p[2])} steps")
def job_gauge():
    s = scene([(100, 119, -1)] * 32, 2); out = []
    for y in (0, 304): s += [poke("scroll", y & 255, y >> 8), *[poke_at("pn_gauge", 0, 1)], poke("t_free", 2), poke("t_stop", 0, 0), poke("t_halted", 0), "wait:60", "snap"]
    _, snaps = yield s
    for f in snaps:
        scr = screen(f); out.append([y - 213 for y in range(213, 229) if scr[y][235] == RGB[6]])
    report("gauge", out[0] == list(range(7)) and out[1] == list(range(9, 16)), f"light lines {out[0][0]}-{out[0][-1]}, then {out[1][0]}-{out[1][-1]}")
def job_pace():
    """The solution at normal speed: how often is a step late?"""
    p, _ = yield play(SOLUTION, 0) + ["wait:2300", peek("late", 1), peek("steps", 2)]
    n = word(p[1]); report("pace", p[0][0] <= n // 50 and n > 330, f"{p[0][0]} late of {n} steps in 46 s")
def job_clock(name, fast):
    """The game against MAME's time, and the ROM's own clock, which is right on a TIKI-100."""
    look = [peek("seconds", 2), peek("steps", 2), peek("tick_count", 2), peek(0xFF92, 1), peek("late", 1)]
    p, _ = yield play((), 0) + ["wait:50"] + look + ["wait:2003"] + look, None, None, False, None, fast        # 40 seconds
    a, b = ([word(x) if len(x) > 1 else x[0] for x in q] for q in (p[:5], p[5:])); hz = (b[2] - a[2] & 65535) / 40; rom = b[3] - a[3] & 255
    report(name, 38 <= a[0] - b[0] <= 40 and 305 <= b[1] - a[1] <= 317 and 62 < hz < 64 and abs(rom - (40 if fast else 20)) < 2, f"in 40 s: the game's clock {a[0] - b[0]} s, {b[1] - a[1]} steps, {hz:.1f} ticks a second, {b[4] - a[4]} late; the ROM's clock {rom} s")
def job_pace2():
    p, _ = yield play(SOLUTION2, 0, 2) + ["wait:3500", peek("late", 1), peek("steps", 2)]
    n = word(p[1]); report("pace, level 2", p[0][0] <= n // 50 and n > 500, f"{p[0][0]} late of {n} steps in 70 s")

JOBS = [("rkeys", job_keys()), ("pace", job_pace()), ("lv2pace", job_pace2()), ("clock", job_clock("clock, as in MAME", False)), ("clock125", job_clock("clock, as on a TIKI-100", True)), ("again", job_again()), ("win", job_win()), ("lose", job_lose()),
        ("rate", job_rate()), ("time", job_time()), ("fall", job_fall()), ("stop", job_stop()), ("dig", job_dig()),
        ("build", job_build()), ("build2", job_build2()), ("swap", job_swap()),
        ("climb", job_climb()), ("glide", job_glide()), ("pop", job_pop()), ("bore", job_bore()), ("mine", job_mine()),
        ("steel", job_steel()), ("water", job_water()), ("trap", job_trap()), ("win2", job_win2()), ("set3", job_set(3, SOLUTION, ((120, 0), (228, 1), (420, 0)), 19)),
        ("set4", job_set(4, SOLUTION2, ((195, 0), (290, 0), (365, 0), (527, 8)), 9)), ("set5", job_set(5, SOLUTION2, ((195, 0), (290, 0), (365, 0), (527, 8)), 9)),
        ("splash4", job_splash(4)), ("splash5", job_splash(5)), ("splash2", job_splash(2)), ("all", job_all()), ("levels", job_levels()),
        ("last", job_last("last Smelle", ["hold:Y1|#10|6"], 1, 0)), ("last2", job_last("last Smelle, paused", ["hold:Y7|#02|6", "wait:20", "hold:Y1|#10|6", "wait:20", "hold:Y7|#02|6"], 1, 0)),
        ("last3", job_last("smell alle, only Stop crabs out", ["hold:Y3|#04|6", "wait:14"] * 2, 0, 5)), ("door", job_door()),
        ("climbs", job_door2("door, climbs up to it", block(12, 15, 48, 54, "sand"), (36, 431, 1), [(2, 0, CLIMB)], (46, 383), 60)),
        ("builds", job_door2("door, builds up to it", [], (40, 431, 1), [(3, 0, BUILD)], (66, 407), 95)),
        ("tab", job_tab()), ("tab2", job_tab2()), ("follow", job_follow()), ("pause", job_pause()),
        ("fast", job_fast()), ("fast2", job_fast2()), ("fast3", job_fast3()), ("gauge", job_gauge()), ("help", job_help()), ("hands", job_hands())]
if __name__ == "__main__": run_jobs(JOBS, sys.argv[1] if len(sys.argv) > 1 else "")
