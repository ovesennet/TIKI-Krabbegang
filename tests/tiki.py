"""tiki.py - drive the real program in MAME, and a model of its screen."""
import os, re, shutil, subprocess, sys, threading
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
from art_tiles import LOOKS
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAME = os.getenv("MAME", r"C:\mame287\mame.exe")
OUT = os.path.join(ROOT, "build", "test125" if os.getenv("TIKI_TICK") == "125" else "test")
ROM_LOCK = threading.Lock()
SYM = {m[1]: int(m[2], 16) for m in re.finditer(r"^(\w+)\s+= \$([0-9A-F]+)",
       open(os.path.join(ROOT, "build", "krabbe.map")).read(), re.M)}
# the tests have levels of their own; TIKI_PACK=game: the real ones (tests/levels)
GAME = os.getenv("TIKI_PACK") == "game"
def data_file(n):
    own = os.path.join(ROOT, "build", "testdata", n)
    return own if not GAME and os.path.exists(own) else os.path.join(ROOT, "build", "data", n)
data = lambda n: open(data_file(n), "rb").read()
SPRITES = data("sprites.bin")
SETS = {n: (d[:4096], d[4096:]) for n in range(1, 10) if os.path.exists(data_file(f"TILES{n}.DAT")) for d in [data(f"TILES{n}.DAT")]}
FLAGS = SETS[1][1]
PAL = [0x21,0x49,0x92,0xF5,0xE9,0x12,0x5B,0xEC,0xFC,0xFE,0xA2,0x44,0x00,0xFF,0x06,0xAD]
p3 = lambda v: v << 5 | v << 2 | v >> 1
RGB = [(p3(b >> 5), p3(b >> 2 & 7), (b & 3) * 85) for b in PAL]
TICK_MS = 16
# MAME gives the CTC 2 MHz and so interrupts at half the TIKI-100's rate. TIKI_TICK=125:
# all tests with the real rate, from a copy of the ROM with half the time constant
FAST = os.getenv("TIKI_TICK") == "125"
def rompath(fast):
    if not fast: return os.path.join(ROOT, "roms")
    d = os.path.join(ROOT, "build", "rom125"); name = os.path.join("tiki100", "tikirom-2.03w.u10")
    with ROM_LOCK:
        if not os.path.exists(os.path.join(d, name)):
            shutil.copytree(os.path.join(ROOT, "roms"), d, dirs_exist_ok=True, ignore=shutil.ignore_patterns("tikirom-2.03w.u10"))
            b = bytearray(open(os.path.join(ROOT, "roms", name), "rb").read()); k = bytes([2, 0x1B, 0xA7, 125]); assert b.count(k) == 1
            b[b.index(k) + 3] = 62; b[0xEFF] = b[0xEFF] + 63 & 255                              # (a spare byte: the ROM's sum must be 0)
            new = os.path.join(d, f"{name}.{os.getpid()}"); open(new, "wb").write(b); os.replace(new, os.path.join(d, name))
    return d
HZ = 50.08

SPACE = "hold:Y1|#10|8"
at_screen = lambda n: "until:%X:%02X:2500" % (SYM["where"], n)      # 1 menu, 2 before a level, 3 levels, 4 how to, 5 error, 6 title
INTRO = [at_screen(1), "wait:3", SPACE, at_screen(2), "wait:12"]    # through the menu to the screen before the level
START = [SPACE, "until:%X:01:2500" % SYM["phase"], "wait:3"]        # space: into the level
def mame(name, steps, disk=None, edit=None, wav=False, drive=None, fast=FAST):
    """steps[0] may be "MENU" (stop at the menu, or an error) or "INTRO" (at the
    screen before the level); otherwise they begin in the level. disk: another
    image to start from; edit: a function that changes the copy first; wav: record
    the sound in sound.wav; drive: a disk that starts the game by itself, in that kind of drive;
    fast: the system's interrupts 125 times a second."""
    d = os.path.join(OUT, name)
    if os.path.exists(os.path.join(d, "t.dsk")): os.chmod(os.path.join(d, "t.dsk"), 0o666)     # a test may have write protected it
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    src, disk, log = disk or os.path.join(ROOT, "build", "game.dsk" if GAME else "test.dsk"), os.path.join(d, "t.dsk"), os.path.join(d, "log.txt")
    shutil.copy(src, disk); os.chmod(disk, 0o666)
    if edit: edit(disk)
    head = {"MENU": [], "INTRO": INTRO}.get(steps[0], INTRO + START)
    steps = ([] if drive else ["until:CC06:C3:900", "wait:150", "post:krabbe\\n"]) + head + steps[steps[0] in ("MENU", "INTRO"):] + ["quit"]
    env = dict(os.environ, TIKI_MAME_LOG=log, TIKI_MAME_STEPS=";".join(steps))
    p = subprocess.Popen([MAME, "tiki100", "-rompath", rompath(fast), "-flop1", disk,
        "-slot1", "", "-slot2", "", "-skip_gameinfo", *(["-fd1797:0", drive] if drive else []),
        # no window and no host input: a window takes the focus, and then keys typed
        # elsewhere on the PC end up at the CP/M prompt
        "-video", "none", "-keyboardprovider", "none", "-mouseprovider", "none",
        "-snapshot_directory", d, "-ctrlrpath", os.path.join(ROOT, "tools", "mame-ctrlr"), "-ctrlr", "tiki",
        "-seconds_to_run", "280", "-nothrottle", "-sound", "none", *(["-wavwrite", os.path.join(d, "sound.wav")] if wav else []),
        "-autoboot_script", os.path.join(ROOT, "tools", "mame-drive.lua")], env=env, cwd=os.path.dirname(MAME),
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try: p.wait(240)
    except subprocess.TimeoutExpired: p.kill(); raise SystemExit(name + ": MAME timed out")
    text = open(log, encoding="utf-8", errors="replace").read()
    bad = re.search(r"^.*(timed out|failed).*$", text, re.M)
    if bad: raise SystemExit(f"{name}: {bad[0][:200]} (see {log})")
    peeks = [bytes.fromhex(m) for m in re.findall(r"^peek \w+ = ([0-9A-F ]+)$", text, re.M)]
    sd = os.path.join(d, "tiki100")
    snaps = [os.path.join(sd, f) for f in sorted(os.listdir(sd))] if os.path.isdir(sd) else []
    return peeks, snaps

def poke(sym, *b): return "poke:%X:%s" % (SYM[sym], bytes(x & 255 for x in b).hex())
def poke_at(sym, at, *b): return "poke:%X:%s" % (SYM[sym] + at, bytes(b).hex())
def peek(a, n): return "peek:%X:%d" % (SYM.get(a, a) if isinstance(a, str) else a, n)
def scene(crabs, stop, scroll=0):
    """Place the crabs, run `stop` steps flat out and halt."""
    return [poke("t_free", 3), "wait:50", poke("t_table", *[v for c in crabs for v in (c[0], c[1] & 255, c[1] >> 8, c[2])]),
            poke("t_scroll", scroll), poke("t_stop", stop, stop >> 8),
            poke("t_cmd", 1), "until:%X:A5:3000" % SYM["t_halted"], "wait:3"]
STATE = [peek("crabs", 512), peek("scroll", 2), peek("work_ticks", 2), peek(0xA800, 2048), peek(0x4000, 16384), peek("cur_x", 3), peek(0xA200, 1536), peek("lv_tiles", 1), peek("glow_now", 1), "snap"]
NS = 9      # peeks in STATE

def model(crabs, scroll, _w, cells, mask, cur, own, tset, glow):
    TILES, FLAGS = SETS[tset[0]]
    sprites = bytearray(SPRITES[:0xA00] + own)      # the last 6 pages are made in the game
    splash = LOOKS[tset[0]][3]                      # and one that drowns splashes in the set's colour
    for i in range(0x650, 0x650 + 120): sprites[i] = sum((splash if n == 6 else n) << k for k in (0, 4) for n in [sprites[i] >> k & 15])
    top = scroll[0] | scroll[1] << 8
    pic = [[0] * 256 for _ in range(208)]
    for vy in range(208):
        y = vy + top
        for x in range(256):
            t = cells[(y >> 3) * 32 + (x >> 3)]
            b = TILES[(t & 127) * 32 + (y & 7) * 4 + (x & 7) // 2]
            c = b >> 4 if x & 1 else b & 15
            if t & 128:
                on = mask[y * 32 + (x >> 3)] >> (7 - (x & 7)) & 1
                plank = 11 if y & 1 else 3
                if FLAGS[t & 127] & 1: c = (c or plank) if on else 0
                elif on: c = plank
            pic[vy][x] = c
    seen = 0
    for i in range(32):
        r = crabs[i * 16:i * 16 + 16]
        if not r[0]: continue
        spr = (r[9] | r[10] << 8) - 0x9800
        vis = False
        for j in range(10):
            vy = (r[2] | r[3] << 8) - 9 + j - top
            if not 0 <= vy < 208: continue
            vis = True
            for k in range(8):
                b = sprites[spr + j * 4 + k // 2]; c = b >> 4 if k & 1 else b & 15
                if c: pic[vy][r[1] * 2 + k] = c
        seen += vis
    cx, cy, col = cur[0] * 2, cur[1] - 16, cur[2] & 15      # the cursor's corners
    if col:
        for a, b in ((0, 0), (1, 0), (2, 0), (0, 1), (0, 2)):
            for x in (cx + a, cx + 11 - a):
                for y in (cy + b, cy + 11 - b):
                    if 0 <= y < 208 and x < 256: pic[y][x] = col
    return pic, seen
def screen(path):
    im = Image.open(path).convert("RGB"); w = im.width // 256
    im = im.crop((0, 0, 256 * w, 256)).resize((256, 256), Image.NEAREST)
    px = list(im.getdata()); return [px[y * 256:y * 256 + 256] for y in range(256)]

results = []
def report(name, ok, text):
    results.append(ok); print(("OK    " if ok else "FAILED ") + name + ": " + text, flush=True)
def colours(tset, glow):
    p = list(PAL); p[0], p[15] = LOOKS[tset][:2]; p[7] = glow
    return [(p3(b >> 5), p3(b >> 2 & 7), (b & 3) * 85) for b in p]
def exact(name, peeks, snap):
    pic, seen = model(*peeks); scr = screen(snap); rgb = colours(peeks[7][0], peeks[8][0])
    bad = [(x, y) for y in range(208) for x in range(256) if scr[y][x] != rgb[pic[y][x]]]
    report(name, not bad, f"{seen} crabs in view, {len(bad)} wrong pixels" + (f", first {bad[:4]}" if bad else ""))
    return seen

NEXT = [poke("sv_opened", 40), "hold:Y12|#02|8", "wait:30", at_screen(2), "wait:12"]     # right arrow: the next level
def play(script=(), free=1, level=1):
    """Start a level with a recorded solution: (step, crab, skill 0-7)."""
    b = [v for s, c, k in script for v in (s & 255, s >> 8, c, k)] + [0, 0]
    return ["INTRO"] + NEXT * (level - 1) + [poke("t_free", free), poke("t_script", *b)] + START
def stop_at(n): return [poke("t_stop", n, n >> 8), poke("t_halted", 0), "until:%X:A5:3000" % SYM["t_halted"]]
def crab(peek, i):
    r = peek[i * 16:i * 16 + 16]
    return dict(state=r[0], x=r[1], y=r[2] | r[3] << 8, dir=1 if r[4] < 128 else -1, count=r[5], fell=r[11], planks=r[12], has=r[13], fuse=r[14])
NAMES = "- walk fall stop dig build shrug climb bore mine splat home burst drown".split()
WALK, FALL, STOP_, DIG_, BUILD_, SHRUG, CLIMB_, BORE_, MINE_, SPLAT, HOME, BURST, DROWN = range(1, 14)
TILE = dict((k, int(v)) for k, v in (l.split() for l in (b"" if GAME else data("tiles.txt")).decode().split("\n") if l))

def run_jobs(jobs, want=""):
    """Each job is one MAME session (own folder and disk) and the check of its
    result: a generator that yields the steps and is sent (peeks, snaps).
    Sessions are timed in emulated time, so they can run side by side."""
    jobs = [(n, j, s if isinstance(s, tuple) else (s,)) for n, j in jobs if want in n for s in [next(j)]]     # (steps[, disk, edit])
    with ThreadPoolExecutor(max(1, min(int(os.getenv("TIKI_JOBS", 8)), (os.cpu_count() or 2) // 2))) as pool:
        # the longest first, so that none of them is left running alone at the end
        first = ["lv2pace", "again", "pace", "win", "time", "scroll"]
        order = sorted(jobs, key=lambda x: first.index(x[0]) if x[0] in first else 99)
        started = {n: pool.submit(mame, n, *s) for n, j, s in order}
        runs = [(n, j, started[n]) for n, j, s in jobs]
        for n, j, r in runs:
            try: j.send(r.result())
            except StopIteration: pass
            except SystemExit as e: report(n, False, str(e))
    print(f"{sum(results)} of {len(results)} passed"); sys.exit(not all(results))
