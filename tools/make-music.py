#!/usr/bin/env python3
"""make-music.py - the menu's tune, to build/data/MUSIKK.DAT, for the AY's three channels.

  python tools/make-music.py          the file
  python tools/make-music.py --wav    ... and build/music.wav, about as it sounds

The file is loaded at $4000, where the ground is while a level is played, and the
player (src/plat/music.asm) keeps its variables in the file's first 38 bytes:

  +0    ticks left of this row, ticks a row (a tick is 16 ms, a row a sixteenth)
  +2    three channels of 12 bytes: place in the order, place in the pattern, rows
        left, rows a note lasts, instrument, place in the instrument, note, 0
  +38   32 instruments' addresses
  +102  96 periods, from C1
  +294  instruments, patterns and orders

Order: patterns' addresses; 0 and an address: go on from there.
Pattern: 0-95 a note, 96-127 notes last 1-32 rows from now on, 128-191 instrument,
  253 let it sound on, 254 a rest, 255 the end.
Instrument, for each tick: volume + 16 tone + 32 noise (its pitch follows) + 64 (a
  number for the period follows) + 128 (semitones follow; this one comes first).
  0: silent from now on. 15: go back as many bytes as the next one says.

Channel A has chords (effects borrow it first), B bass and drums, C the melody.
"""
import os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORG, SPEED, CLOCK, TICK = 0x4000, 8, 125000, .016
CHANS, INSTS, PERIODS, START = 2, 38, 102, 294
TONE, NOISE, FINE, SEMI = 16, 32, 64, 128

def step(vol, semi=0, fine=0, noise=None, tone=True):
    b = [vol | (TONE if tone else 0) | (NOISE if noise is not None else 0) | (FINE if fine else 0) | (SEMI if semi else 0)]
    if semi: b.append(semi & 255)
    if fine: b.append(fine & 255)
    if noise is not None: b.append(noise)
    return bytes(b)
def back(*steps): body = b"".join(steps); return body + bytes((15, len(body)))
STOP = b"\0"
INST = {}
# steel drum: a bright edge, then a long fall
INST["pan"] = step(14, 12) + step(15) + step(14, 12) + b"".join(step(v) * n for v, n in ((13, 2), (12, 3), (11, 4), (10, 5), (9, 6), (8, 7), (7, 8), (6, 9), (5, 9), (4, 9), (3, 9))) + STOP
INST["echo"] = b"".join(step(v) * n for v, n in ((7, 2), (6, 3), (5, 4), (4, 4), (3, 4), (2, 3))) + STOP
# a soft pipe with vibrato
WAVE = [0, 1, 2, 2, 1, 0, -1, -2, -2, -1]
INST["pipe"] = step(9) + step(11) + step(13) * 2 + step(12) * 9 + b"".join(step(12, fine=f) for f in WAVE) + b"".join(step(11, fine=f) for f in WAVE) + back(*(step(10, fine=f) for f in WAVE))
SHAPES = {"047": (0, 4, 7), "049": (0, 4, 9), "059": (0, 5, 9), "038": (0, 3, 8), "037": (0, 3, 7), "058": (0, 5, 8)}
for n, sh in SHAPES.items():
    INST["stab" + n] = b"".join(step(v, sh[i % 3]) for i, v in enumerate((11, 11, 11, 10, 10, 9, 9, 8, 7, 6, 5, 4, 3, 2))) + STOP
    INST["pad" + n] = b"".join(step(v, sh[i % 3]) for i, v in enumerate((5, 6, 7, 8, 8, 8, 9, 9, 9))) + b"".join(step(8, s) for s in sh * 4) + back(*(step(7, s) for s in sh))
# bass; and with a drum first, so that one channel does for both
low = lambda *v: b"".join(step(x) * n for x, n in v) + STOP
INST["bass"] = low((13, 3), (12, 4), (11, 5), (10, 6), (9, 8), (8, 10), (7, 12), (6, 14))
INST["kick"] = step(15, 24, noise=20) + step(15, 14) + step(14, 7) + low((13, 3), (12, 4), (11, 5), (10, 6), (9, 8), (8, 10), (7, 12))
INST["snare"] = step(14, 19, noise=8) + step(13, 14, noise=10) + step(11, noise=9, tone=False) + step(9, noise=8, tone=False) + step(7, noise=7, tone=False) + low((11, 4), (10, 5), (9, 7), (8, 9))
INST["hat"] = step(8, noise=1, tone=False) + step(5, noise=1, tone=False) + low((11, 3), (10, 3), (9, 4), (8, 5), (6, 5))
NAMES = list(INST)

SCALE = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def note(n): m = re.match(r"([A-G])(#?)(\d)$", n); return SCALE[m[1]] + len(m[2]) + 12 * (int(m[3]) - 1)
def pattern(events, bars):
    """events: (instrument, note or "-" rest or "=" go on, rows)."""
    out, inst, rows, total = bytearray(), None, None, 0
    for i, n, r in events:
        total += r
        while r:
            q = min(r, 32)
            if q != rows: out.append(95 + q); rows = q
            if n in ("-", "="): out.append(254 if n == "-" else 253)
            else:
                if i != inst: out.append(128 + NAMES.index(i)); inst = i
                out.append(n)
            r -= q; n = "=" if n != "-" else n
    assert total == bars * 16, (total / 16, bars)
    return bytes(out) + b"\xff"
def melody(inst, text):                 # "E5:3"; "-:2" is an echo of the last note
    ev, last = [], None
    for t in text.split():
        if t == "|": continue
        n, r = t.split(":"); r = int(r)
        if n == "-": ev.append(("echo", last, r) if last is not None else (None, "-", r))
        else: last = note(n); ev.append((inst, last, r))
    return ev

# --- the tune ------------------------------------------------------------------------
# chord: bass note, fifth or another companion, the arpeggio's lowest note and shape
CHORD = {"C": ("C3", "G2", "C4", "047"), "Am": ("A2", "E3", "C4", "049"), "F": ("F2", "C3", "C4", "059"), "G": ("G2", "D3", "B3", "038"),
         "Dm": ("D3", "A2", "D4", "037"), "Em": ("E2", "B2", "B3", "058"), "E": ("E2", "B2", "B3", "059")}
A = "C Am F G C Am Dm,G C".split()
B = "F G Em Am F G C G".split()
M = "Am Em F C Dm Am E G".split()
halves = lambda bar: (bar.split(",") * 2)[:2]
def groove(bars, fill=True):            # calypso: 3 + 3 + 2, kick and snare in turn
    ev = []
    for k, bar in enumerate(bars):
        for h, c in enumerate(halves(bar)):
            r, f, *_ = CHORD[c]; r, f = note(r), note(f)
            if fill and k == len(bars) - 1 and h: ev += [("kick", r, 2), ("snare", r, 2), ("snare", f, 1), ("snare", f, 1), ("snare", r, 2)]
            else: ev += [("kick", r if not h else f, 3), ("hat", r + 12, 1), ("snare", r, 2), ("hat", f if not h else r + 12, 2)]
    return ev
def calm(bars):                         # by moonlight: long notes, few drums
    ev = []
    for bar in bars:
        r, f, *_ = CHORD[bar]; r, f = note(r), note(f)
        ev += [("kick", r, 6), ("hat", r + 12, 2), ("bass", f, 4), ("hat", r, 2), ("hat", r + 12, 2)]
    return ev
def stabs(bars):                        # chords off the beat
    return [e for bar in bars for c in halves(bar) for e in ((None, "-", 2), ("stab" + CHORD[c][3], note(CHORD[c][2]), 2)) * 2]
def push(bars):                         # 3 + 3 + 2
    return [e for bar in bars for c in halves(bar) for r in (3, 3, 2) for e in (("stab" + CHORD[c][3], note(CHORD[c][2]), r),)]
def pads(bars): return [("pad" + CHORD[b][3], note(CHORD[b][2]), 16) for b in bars]
TUNE_A = """E5:3 G5:3 E5:2 C5:3 D5:3 E5:2 | C5:3 A4:3 C5:2 E5:6 -:2 | F5:3 A5:3 F5:2 D5:3 E5:3 F5:2 | D5:3 B4:3 D5:2 G5:6 -:2 |
            E5:3 G5:3 E5:2 C5:3 D5:3 E5:2 | A5:3 G5:3 E5:2 C5:4 E5:4 | F5:3 E5:3 D5:2 B4:3 D5:3 G5:2 | C5:3 G4:3 E4:2 C5:6 -:2"""
TUNE_A2 = """E5:2 F5:1 G5:3 E5:2 C5:2 C5:1 D5:3 E5:2 | C5:3 A4:3 C5:2 E5:4 -:2 E5:2 | F5:2 G5:1 A5:3 F5:2 D5:2 D5:1 E5:3 F5:2 | D5:3 B4:3 D5:2 G5:4 -:2 G5:2 |
             C6:3 G5:3 E5:2 C5:3 D5:3 E5:2 | A5:3 G5:3 E5:2 C5:2 D5:2 E5:4 | F5:3 E5:3 D5:2 B4:3 D5:3 G5:2 | C5:3 E5:3 G5:2 C6:4 -:4"""
TUNE_B = """A5:6 G5:2 F5:4 C5:4 | B5:6 A5:2 G5:4 D5:4 | G5:3 B5:3 G5:2 E5:6 -:2 | A5:2 B5:2 C6:4 B5:2 A5:2 E5:4 |
            A5:6 G5:2 F5:4 A5:4 | G5:3 F5:3 D5:2 B4:4 D5:4 | E5:3 D5:3 C5:2 G5:6 -:2 | G5:3 F5:3 D5:2 B4:3 A4:3 G4:2"""
TUNE_M = """E5:8 C5:4 A4:4 | B4:6 C5:2 B4:4 G4:4 | A4:8 C5:4 F5:4 | E5:6 D5:2 C5:8 |
            D5:8 F5:4 A5:4 | G5:6 E5:2 C5:8 | B4:4 D5:4 E5:4 G#5:4 | B5:6 A5:2 G5:4 D5:4"""
INTRO = "C F C G".split()
SECTIONS = dict(                        # chords, bass, melody, bars
    intro=(stabs(INTRO), groove(INTRO), [(None, "-", 48)] + melody("pan", "G4:3 A4:3 B4:2 D5:3 F5:3 G5:2"), 4),
    a=(stabs(A), groove(A), melody("pan", TUNE_A), 8),
    a2=(stabs(A), groove(A), melody("pan", TUNE_A2), 8),
    b=(push(B), groove(B), melody("pipe", TUNE_B), 8),
    m=(pads(M), calm(M), melody("pipe", TUNE_M), 8))
ORDER, AGAIN = "intro a a2 b a m b a2".split(), 1        # after the last one: from number AGAIN

def build():
    data = bytearray(START); at = lambda: ORG + len(data)
    def put(b): a = at(); data.extend(b); return a
    def word(p, v): data[p:p + 2] = bytes((v & 255, v >> 8))
    assert len(NAMES) <= 32
    for i, n in enumerate(NAMES): word(INSTS + 2 * i, put(INST[n]))
    for n in range(96): word(PERIODS + 2 * n, round(CLOCK / (440 * 2 ** ((n + 12 - 57) / 12))))
    seen = {}
    where = {(s, c): seen.get(p) or seen.setdefault(p, put(p)) for s, x in SECTIONS.items() for c in range(3) for p in [pattern(x[c], x[3])]}
    end, silent = put(b"\xff"), put(STOP)
    data[0:2] = bytes((1, SPEED))
    for c in range(3):
        a = at(); put(b"".join(where[s, c].to_bytes(2, "little") for s in ORDER) + b"\0\0" + (a + 2 * AGAIN).to_bytes(2, "little"))
        p = CHANS + 12 * c; word(p, a); word(p + 2, end); data[p + 4:p + 6] = b"\1\1"; word(p + 6, silent); word(p + 8, silent)
    if len(data) > 0x4000: raise SystemExit(f"make-music: {len(data)} bytes, and there is room for 16384")
    return bytes(data)

def play(data, ticks):
    """The player: for each tick and channel (tone, noise, noise pitch, period, volume)."""
    m = bytearray(data); w = lambda a: m[a - ORG] | m[a - ORG + 1] << 8; out = []
    ch = [dict(order=w(ORG + p), pat=w(ORG + p + 2), left=1, rows=1, inst=w(ORG + p + 6), at=w(ORG + p + 8), note=0) for p in (2, 14, 26)]; left = m[0]
    for _ in range(ticks):
        left -= 1
        if not left:
            left = m[1]
            for c in ch:
                c["left"] -= 1
                while not c["left"]:
                    b = m[c["pat"] - ORG]; c["pat"] += 1
                    if b < 96: c.update(note=b, at=c["inst"], left=c["rows"])
                    elif b < 128: c["rows"] = b - 95
                    elif b < 192: c["inst"] = w(ORG + INSTS + 2 * (b - 128))
                    elif b == 253: c["left"] = c["rows"]
                    elif b == 254: c.update(at=SILENT(data), left=c["rows"])
                    else:
                        if not w(c["order"]): c["order"] = w(c["order"] + 2)
                        c["pat"] = w(c["order"]); c["order"] += 2
        now = []
        for c in ch:
            a = c["at"] - ORG
            if m[a] == 15: a -= m[a + 1]
            b = m[a]
            if not b: now.append((0, 0, 0, 0, 0)); continue
            a += 1; n, fine, noise = c["note"], 0, 0
            if b & SEMI: n += (m[a] ^ 128) - 128; a += 1
            if b & FINE: fine = (m[a] ^ 128) - 128; a += 1
            if b & NOISE: noise = m[a]; a += 1
            assert 0 <= n < 96
            now.append((b >> 4 & 1, b >> 5 & 1, noise, w(ORG + PERIODS + 2 * n) + fine, b & 15)); c["at"] = a + ORG
        out.append(now)
    return out
def SILENT(data): return data[CHANS + 6] | data[CHANS + 7] << 8
BARS = {s: SECTIONS[s][3] for s in SECTIONS}
LENGTH = sum(BARS[s] for s in ORDER) * 16 * SPEED         # ticks until it begins again

def wav(path, ticks):
    import numpy as np, wave
    rate = 44100; vols = [0] + [2 ** ((v - 15) / 2) for v in range(1, 16)]; rng = np.random.default_rng(1)
    phase = [0.0] * 3; per = round(rate * TICK); out = []; tab = play(build(), ticks)
    hiss = rng.integers(0, 2, 1 << 18) * 2 - 1; at = 0.0
    for now in tab:
        x = np.zeros(per); t = np.arange(per)
        noise = max((n[2] for n in now if n[1]), default=1); idx = at + t * (CLOCK / max(1, noise) / rate); at = (idx[-1] + CLOCK / max(1, noise) / rate) % (1 << 17)
        for c, (tone, ns, _, p, v) in enumerate(now):
            y = np.ones(per)
            if tone and p: f = CLOCK / p / rate; y = np.where((phase[c] + t * f) % 1 < .5, 1.0, 0.0); phase[c] = (phase[c] + per * f) % 1
            if ns: y = y * (hiss[idx.astype(int)] > 0)
            if tone or ns: x += (y - .5) * vols[v]
        out.append(x)
    x = np.concatenate(out); x = np.convolve(x, np.ones(4) / 4, "same") / 3
    w = wave.open(path, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes((x * 40000).clip(-32767, 32767).astype("<i2").tobytes()); w.close()

if __name__ == "__main__":
    d = build(); os.makedirs(os.path.join(ROOT, "build", "data"), exist_ok=True)
    open(os.path.join(ROOT, "build", "data", "MUSIKK.DAT"), "wb").write(d.ljust(-(-len(d) // 128) * 128, b"\0"))
    if "--wav" in sys.argv: wav(os.path.join(ROOT, "build", "music.wav"), LENGTH)
    print(f"make-music: {len(d)} bytes, {len(NAMES)} instruments, {LENGTH * TICK:.0f} s before it repeats")
