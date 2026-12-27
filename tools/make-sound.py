#!/usr/bin/env python3
"""make-sound.py - the sound effects, to build/data/sound.inc (numbers) and sounddat.inc.

An effect is a priority and a list of steps, each up to 255 ticks of 16 ms:
  s(ticks, volume 0-15, tone=Hz or a note, to=Hz it glides to, noise=0-31 (31: deepest), end=volume at its end)
The AY has one noise generator, so the last step to ask decides its pitch.
"""
import os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TICK, CLOCK = .016, 125000              # AY at 2 MHz: Hz = 125000 / period

def hertz(n):
    if not isinstance(n, str): return n
    m = re.match(r"([A-G])(#?)(\d)$", n)
    return 440 * 2 ** ((dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)[m[1]] + len(m[2]) - 9) / 12 + int(m[3]) - 4)
def s(ticks, vol, tone=None, to=None, noise=None, end=None):
    per = round(CLOCK / hertz(tone)) if tone else 0
    slide = round((CLOCK / hertz(to) - per) / max(1, ticks - 1)) if to else 0
    fade = 0 if end is None else round((vol - end) * 16 / max(1, ticks - 1))
    last = per + slide * (ticks - 1)
    assert 1 <= ticks <= 255 and 0 <= vol <= 15 and -128 <= slide <= 127 and 0 <= fade <= 255, (ticks, vol, slide, fade)
    assert not tone or (1 <= per < 4096 and 1 <= last < 4096), (per, last)
    return ticks, (128 if tone else 0) | (64 if noise is not None else 0) | (noise or 0), per, slide, vol * 16 + (15 if vol else 0), fade
def rest(ticks): return s(ticks, 0)
def tune(vol, *notes):                  # (note, ticks): each one fades a little
    return [rest(t) if n == "-" else s(t, vol, n, end=max(vol - 5, 0)) for n, t in notes]

EFFECTS = dict(                         # in the order of their numbers
    DIG=(1, [s(2, 10, noise=12), s(3, 8, noise=20, end=3)]),
    BORE=(1, [s(2, 10, noise=5), s(2, 7, noise=9, end=3)]),
    MINE=(1, [s(1, 11, 1500, noise=2), s(4, 9, noise=16, end=2)]),
    STEP=(2, [s(1, 11, 500, noise=3), s(3, 10, 420, 330, end=4)]),
    TICK=(2, [s(1, 10, 1300), s(1, 6, 1300)]),
    MOVE=(3, [s(2, 9, 900, end=6)]),
    HOME=(4, [s(3, 11, "G5"), s(5, 12, "C6", end=3)]),
    CHOOSE=(5, [s(2, 11, "E5"), s(4, 11, "B5", end=4)]),
    SKILL=(5, [s(2, 12, "A5"), s(4, 12, "E6", end=4)]),
    DROWN=(5, [s(3, 11, 230, 330), rest(1), s(3, 11, 290, 430), rest(1), s(4, 11, 380, 640, end=5)]),
    SPLAT=(6, [s(2, 13, noise=6), s(7, 13, 240, 100, noise=22, end=3)]),
    TRAP=(6, [s(1, 14, 900, noise=1), s(2, 13, 300, noise=4), s(6, 12, 130, noise=18, end=2)]),
    REFUSE=(6, [s(3, 11, 130), rest(2), s(4, 11, 110, end=6)]),
    LAST=(6, [s(2, 13, 2100), rest(2), s(2, 13, 2100)]),
    HATCH=(6, [s(5, 9, 110, 150, noise=24), s(5, 10, 125, 185, noise=20), s(2, 13, 260, noise=8), s(5, 12, 160, noise=16, end=2)]),
    TIME=(7, [s(2, 13, "A6"), s(4, 11, "A6", end=3)]),
    BURST=(8, [s(3, 15, 420, 270, noise=6), s(20, 15, 110, 45, noise=30, end=1)]),
    WON=(9, tune(13, ("G4", 7), ("C5", 7), ("E5", 7), ("D5", 7), ("G5", 14), ("E5", 7), ("G5", 7), ("C6", 34))),
    WON2=(9, tune(10, ("E4", 7), ("G4", 7), ("C5", 7), ("B4", 7), ("D5", 14), ("C5", 7), ("D5", 7), ("E5", 34))),
    LOST=(9, tune(13, ("E4", 10), ("D#4", 10), ("D4", 10)) + [s(30, 13, "C#4", "A3", end=2)]),
    LOST2=(9, tune(10, ("C4", 10), ("B3", 10), ("A#3", 10)) + [s(30, 10, "A3", "F3", end=1)]),
)
if __name__ == "__main__":
    out = os.path.join(ROOT, "build", "data"); names = list(EFFECTS)
    head = [f"SFX_{n:7} equ {i}" for i, n in enumerate(names)]
    open(os.path.join(out, "sound.inc"), "w", newline="\n").write("\n".join(head) + "\n")
    text = ["sfx_tab:                        ; for each: where, priority"]
    for n in names: text += [f"    defw    sfx_{n}", f"    defb    {EFFECTS[n][0]}"]
    for n in names:
        text += [f"sfx_{n}:"] + [f"    defb    {t}, {f}, {p & 255}, {p >> 8}, {sl & 255}, {v}, {fade}" for t, f, p, sl, v, fade in EFFECTS[n][1]] + ["    defb    0"]
    open(os.path.join(out, "sounddat.inc"), "w", newline="\n").write("\n".join(text) + "\n")
    print(f"make-sound: {len(names)} effects, {sum(3 + 7 * len(e[1]) + 1 for e in EFFECTS.values())} bytes")
