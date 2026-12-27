#!/usr/bin/env python3
"""sound/run.py - the sounds, in MAME: what is written to the AY, and what is heard.

  python tests/sound/run.py [part of a test's name]

- Each effect is played alone and recorded: the AY must get what make-sound.py says
  for every tick, and the recording must have its tones, and then silence.
- Whole levels are played: each event of the simulator must have asked for its sound.
- In every run: register 14 only gets scroll positions, register 7 keeps the port an
  output, channel C (the music's: tests/music) is only silenced, and no tone is left hanging while the disk is read.
"""
import importlib, os, sys, wave
os.environ["TIKI_PACK"] = "game"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "..", "tools")]
from tiki import *
import numpy as np
import levels as game, sim
tryout = importlib.import_module("try"); make = importlib.import_module("make-sound")
FX, NAMES_FX = make.EFFECTS, list(make.EFFECTS)
LISTEN = ["ay", "reads:%X:%d" % (SYM["sfx_tab"], 3 * len(FX))]
def go(name, steps, **k):
    """Run it: peeks, pictures, the AY's (time, register, value), the effects asked for (time, name)."""
    p, f = mame("s" + name, steps, **k); ay, asked = [], []
    for l in open(os.path.join(OUT, "s" + name, "log.txt"), encoding="utf-8", errors="replace"):
        w = l.replace(",", ".").split()
        if len(w) == 4 and w[0] == "ay": ay.append((float(w[1]), int(w[2]), int(w[3])))
        if len(w) == 3 and w[0] == "read":
            n = int(w[2], 16) - SYM["sfx_tab"]
            if n % 3 == 0: asked.append((float(w[1]), NAMES_FX[n // 3]))
    bad = [a for a in ay if a[1] not in (0, 1, 2, 3, 6, 7, 8, 9, 14) and a[1:] != (10, 0) or a[1] == 7 and a[2] & 0xC0 != 0x40]
    # a tone is written again every tick; what stands longer hangs
    hang, on = 0, {8: None, 9: None}
    for t, r, v in ay:
        if r in on:
            if on[r]: hang = max(hang, t - on[r])
            on[r] = t if v else None
    left = [r for r in on if on[r]]
    report(name + ", the AY's rules", ay and not bad and hang < .11 and not left, f"{len(ay)} writes, {len(bad)} forbidden, longest unattended tone {hang * 1000:.0f} ms, {len(left)} left on")
    return p, f, ay, asked

def expected(steps):
    """For each tick: mixer bits (tone, noise), noise pitch, period, volume."""
    out = []
    for ticks, fl, per, slide, vol, fade in steps:
        for i in range(ticks): out.append((fl >> 7, fl >> 6 & 1, fl & 31, per + slide * i, max(0, vol - fade * i) >> 4))
    return out
def ticks_of(ay, ch):
    """What a channel had at each tick: a tick ends with its volume."""
    r, out = {}, []
    for t, reg, v in ay:
        r[reg] = v
        if reg == 8 + ch:
            m = r.get(7, 0x7F) >> ch
            out.append((t, (1 - (m & 1), 1 - (m >> 3 & 1), r.get(6, 0), r[ch * 2] | r[ch * 2 + 1] << 8, v)))
    return out
def t_effects(ch, names):
    s = ["MENU", at_screen(1), "wait:30", *LISTEN]; at = SYM["snd_chan"] + 10 * ch
    where = lambda n: SYM["sfx_" + n]
    for n in names:
        s += ["poke:%X:%s" % (at, bytes((FX[n][0], NAMES_FX.index(n) + 1, where(n) & 255, where(n) >> 8, 1)).hex()), poke("snd_on", 1), "wait:%d" % (sum(x[0] for x in FX[n][1]) * 4 // 5 + 25)]
    p, f, ay, _ = go(f"effects{ch}{names[0]}", s, wav=True)
    got = ticks_of(ay, ch); w = wave.open(os.path.join(OUT, f"seffects{ch}{names[0]}", "sound.wav")); rate = w.getframerate()
    snd = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, w.getnchannels()).astype(float); snd = snd[:, np.argmax(snd.max(0) - snd.min(0))]
    i = 0
    for n in names:
        want = expected(FX[n][1]); mine = got[i:i + len(want)]; end = got[i + len(want)] if i + len(want) < len(got) else None; i += len(want) + 1
        same = sum(g[0] == e[0] and g[1] == e[1] and (not e[1] or g[2] == e[2]) and (not e[0] or g[3] == e[3]) and g[4] == e[4] for (_, g), e in zip(mine, want))
        # the recording: the loudest tone of each run of ticks with a steady pitch, against the AY's
        notes = []; t0 = 0
        for ticks, fl, per, slide, vol, fade in FX[n][1]:
            if fl & 128 and not fl & 64 and ticks >= 4 and abs(slide) * ticks < per * .05:
                a, b = mine[t0][0] + .012, mine[t0 + ticks - 1][0] + .012; x = snd[int(a * rate):int(b * rate)]; x = (x - x.mean()) * np.hanning(len(x))
                f = np.abs(np.fft.rfft(x, 1 << 16)); notes.append((make.CLOCK / (per + slide * ticks / 2), np.argmax(f) * rate / 65536))
            t0 += ticks
        t = mine[0][0]; body = snd[int(t * rate):int(end[0] * rate)] if end else snd[:0]; after = snd[int((end[0] + .1) * rate):int((end[0] + .25) * rate)] if end else snd[:0]
        off = max((abs(b / a - 1) for a, b in notes), default=0)
        ok = same == len(want) and end and end[1][4] == 0 and off < .04 and np.ptp(body) > 300 and np.ptp(after) < 40
        report(f"{n} on {'AB'[ch]}", ok, f"{same} of {len(want)} ticks right, {len(notes)} tones" + (f" within {off * 100:.1f} %" if notes else "") + f", heard {np.ptp(body) if len(body) else 0:.0f}, afterwards {np.ptp(after) if len(after) else -1:.0f}")

class Heard(sim.Sim):
    """The simulator, counting the sounds the game should ask for."""
    def __init__(s, level): super().__init__(level); s.fx = dict.fromkeys(NAMES_FX, 0); s.fx["HATCH"] = 1
    def give(s, c, k):
        ok = super().give(c, k); s.fx["SKILL"] += ok; return ok
    def step(s):
        for c in s.slots:
            if c and c.state < sim.SPLAT and c.fuse > 1 and (c.fuse - 1) % 8 == 0: s.fx["TICK"] += 1
        a = s.sec, s.home; super().step(); s.fx["HOME"] += s.home - a[1]; s.fx["TIME"] += s.sec != a[0] and s.sec <= 10
    def die(s, c, why): super().die(c, why); s.fx[dict(fall="SPLAT", out="SPLAT", drown="DROWN", trap="TRAP", burst="BURST")[why]] += 1
    def edit(s, x, y, n, put):
        super().edit(x, y, n, put)
        if put: s.laid += 1
        elif n in (10, 12) or n == 2 and s.digging: s.fx[{10: "BORE", 12: "MINE", 2: "DIG"}[n]] += 1
    laid = 0; digging = True
    def burst(s, c): s.digging = False; super().burst(c); s.digging = True
def t_level(level, solved):
    """A whole level, played flat out: is every event heard?"""
    l = game_levels[level - 1]; tempo = game.LEVELS[level - 1][8]; s = Heard(l); s.rate = tempo or s.rate
    plan = list(tryout.play(l, game.SOLVE[level], tempo=tempo).log) if solved else []; b = [v for a, c, k in plan for v in (a & 255, a >> 8, c, k)] + [0, 0]
    todo = list(plan)
    while not s.over():
        while todo and todo[0][0] == s.steps: a = todo.pop(0); s.give(s.slots[a[1]], a[2])
        for c in s.slots:
            if c: c.n = c.planks if c.state == sim.BUILDS else 0
        s.step()
        for c in s.slots:
            if c and c.state in (sim.BUILDS, sim.SHRUG) and c.n and c.planks == c.n - 1: s.fx["LAST" if c.planks < 3 else "STEP"] += 1
    won = s.home >= l.need
    for n in ("WON", "WON2") if won else ("LOST", "LOST2"): s.fx[n] = 1
    p, f, ay, asked = go(f"level{level}{'' if solved else 'idle'}", ["MENU", at_screen(1), "wait:3", poke("sv_opened", 40), poke("level_no", level - 1), SPACE, at_screen(2), "wait:30", *LISTEN, poke("t_free", 1), poke("t_script", *b), poke("t_stop", 1, 0), SPACE,
        "until:%X:A5:3000" % SYM["t_halted"], poke("rate", tempo or l.rate), poke("t_stop", 0, 0), poke("t_halted", 0), "until:%X:02:9000" % SYM["phase"], "wait:220", peek("n_home", 2)])
    s.fx["CHOOSE"] = 1; got = {n: sum(a[1] == n for a in asked) for n in NAMES_FX}
    wrong = {n: (got[n], s.fx[n]) for n in NAMES_FX if got[n] != s.fx[n]}
    report(f"level {level}{'' if solved else ', nobody helps'}, every event has its sound", not wrong and p[0][0] == s.home, ", ".join(f"{n} {v}" for n, v in got.items() if v) + (f"; WRONG (is, should be): {wrong}" if wrong else ""))
    return got
def t_keys():
    """The keys' sounds, L, and silence while the disk is read and after BRYT."""
    names = lambda a, n: [x[1] for x in a if n[0] <= x[0] < n[1]]
    L, N = "hold:Y6|#40|6", "hold:Y5|#08|6"
    marks = [peek("muted", 1), "wait:40"]
    s = ["MENU", at_screen(1), "wait:30", *LISTEN, "hold:Y9|#80|6", "wait:40", SPACE, at_screen(3), "wait:40", "hold:Y12|#02|6", "wait:40", SPACE, "wait:40", "hold:Y8|#08|6", "wait:40", SPACE, at_screen(2), "wait:12", *START]
    # in the level: a skill, the space bar where no crab is, then L and the same again
    s += ["wait:30", "hold:Y3|#10|6", "wait:30", "hold:Y1|#10|6", "wait:60", peek("muted", 1), L, "wait:20", peek("muted", 1), "hold:Y3|#10|6", "wait:30", "hold:Y1|#10|6", "wait:60"]
    s += [N, "until:%X:00:500" % SYM["phase"], "until:%X:01:2500" % SYM["phase"], "wait:60", peek("muted", 1), L, "wait:60", peek("muted", 1), "hold:Y1|#04|6", at_screen(1), "wait:60"]
    p, f, ay, asked = go("keys", s); seq = [a[1] for a in asked]
    want = ["MOVE", "CHOOSE", "MOVE", "CHOOSE", "REFUSE", "MOVE", "CHOOSE", "CHOOSE", "HATCH", "MOVE", "REFUSE", "CHOOSE"]
    report("keys, their sounds, and none while L has it off", seq == want and [x[0] for x in p] == [0, 1, 1, 0], " ".join(seq) + f"; off: {[x[0] for x in p]}")
def t_scroll():
    """Scrolling while many sounds play: both use the AY."""
    s = ["MENU", at_screen(1), "wait:3", poke("sv_opened", 40), poke("level_no", 19), SPACE, at_screen(2), "wait:12"] + START + LISTEN
    for i in range(8): s += [poke("t_scroll", 1 if i % 2 == 0 else 255), "poke:%X:%s" % (SYM["snd_chan"], bytes((8, 17, SYM["sfx_BURST"] & 255, SYM["sfx_BURST"] >> 8, 1)).hex()), poke("snd_on", 1), "wait:60"]
    p, f, ay, _ = go("scroll", s + [poke("t_scroll", 0), "wait:60", peek("hw_scroll", 1), peek("scroll", 2)])
    r14 = [v for t, r, v in ay if r == 14]; jumps = {(b - a) & 255 for a, b in zip(r14, r14[1:])}
    report("scroll, only small steps in register 14", len(r14) > 100 and jumps <= {2, 4, 252, 254} and r14[-1] == p[0][0], f"{len(r14)} writes, steps {sorted(jumps)}, ends at {r14[-1]}")
def t_cost():
    """32 crabs falling, and both channels always busy: time for a step."""
    def ms(busy):
        crabs = [(4 + i % 16 * 7, 20 + i // 16 * 60, 1) for i in range(32)]
        long = "poke:%X:%s" % (SYM["snd_chan"], (bytes((9, 18, SYM["sfx_WON"] & 255, SYM["sfx_WON"] >> 8, 200, 100, 0, 0, 240, 0)) + bytes((9, 19, SYM["sfx_WON2"] & 255, SYM["sfx_WON2"] >> 8, 200, 120, 0, 0, 240, 0))).hex())
        p, _ = mame(f"scost{busy}", scene(crabs, 2) + [peek("work_ticks", 2)] + ([long, poke("snd_on", 1)] if busy else [poke("muted", 1)]) + [poke("t_stop", 10, 0), poke("t_halted", 0), "until:%X:A5:3000" % SYM["t_halted"], peek("work_ticks", 2)])
        a, b = (x[0] | x[1] << 8 for x in p); return (b - a) * TICK_MS / 8
    quiet, busy = ms(0), ms(1); report("cost", busy - quiet <= 5, f"a step takes {quiet:.0f} ms without sound, {busy:.0f} with two at once")

if __name__ == "__main__":
    want = sys.argv[1] if len(sys.argv) > 1 else ""; game_levels = sim.load(); heard = {}
    def level(n, solved): 
        for k, v in t_level(n, solved).items(): heard[k] = heard.get(k, 0) + v
    half = len(NAMES_FX) // 2
    jobs = [("effects A1", lambda: t_effects(0, NAMES_FX[:half])), ("effects A2", lambda: t_effects(0, NAMES_FX[half:])), ("effects B1", lambda: t_effects(1, NAMES_FX[:half])), ("effects B2", lambda: t_effects(1, NAMES_FX[half:])),
            ("keys", t_keys), ("scroll", t_scroll), ("cost", t_cost)] + [(f"level{n}", lambda n=n, k=k: level(n, k)) for n, k in ((7, 1), (10, 1), (33, 1), (35, 1), (3, 0), (4, 0), (14, 0))]
    def run(j):
        try: j[1]()
        except (SystemExit, Exception) as e: report(j[0], False, f"{type(e).__name__}: {e}")
    with ThreadPoolExecutor(int(os.getenv("TIKI_JOBS", 8))) as pool: list(pool.map(run, [j for j in jobs if want in j[0]]))
    if not want:
        never = [n for n in NAMES_FX if not heard.get(n) and n not in ("MOVE", "REFUSE")]
        report("every sound was asked for in some level", not never, "never: " + " ".join(never) if never else f"{len(NAMES_FX)} effects, two of them by keys only")
    print(f"{sum(results)} of {len(results)} passed"); sys.exit(not all(results))
