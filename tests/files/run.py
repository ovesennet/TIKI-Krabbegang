#!/usr/bin/env python3
"""run.py - tests of the menu, the files and the saved progress, in MAME.

  python tests/files/run.py [part of a test's name]

Each test has its own copy of the disk image, and may change it first. What the
game wrote is read back from the image after MAME has closed.
"""
import importlib.util, os, stat, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tiki import *
_s = importlib.util.spec_from_file_location("dsk", os.path.join(ROOT, "tools", "dsk-addfile.py")); dsk = importlib.util.module_from_spec(_s); _s.loader.exec_module(dsk)
word = lambda p: p[0] | p[1] << 8
KEY = dict(up="Y9|#10", down="Y9|#80", left="Y8|#08", right="Y12|#02", space="Y1|#10", bryt="Y1|#04")
def key(k, wait=20): return ["hold:%s|6" % KEY[k], f"wait:{wait}"]
SOLUTION = [(100, 0, 3), (190, 1, 7), (286, 2, 4)]
over = "until:%X:02:9000" % SYM["phase"]
script = lambda s: [poke("t_free", 1), poke("t_script", *[v for a, c, k in s for v in (a & 255, a >> 8, c, k)], 0, 0)]
STAT = [peek("where", 1), peek("sv_opened", 1), peek("sv_best", 3), peek("level_no", 1), peek("save_failed", 1)]
image = lambda name: os.path.join(OUT, name, "t.dsk")

def on_disk(path, name):
    """A file's bytes from a 400 KB image, or None."""
    img = open(path, "rb").read(); at = 0x2800; got = {}
    for i in range(128):
        e = img[at + i * 32: at + i * 32 + 32]
        if e[0] == 0 and bytes(b & 127 for b in e[1:12]) == name:
            got[e[12] | e[14] << 5] = b"".join(img[at + b * 2048: at + b * 2048 + 2048] for b in e[16:32] if b)[: ((e[12] & 1) * 128 + e[15]) * 128]
    return b"".join(got[k] for k in sorted(got)) if got else None
def remove(*names):
    def edit(path):
        img = bytearray(open(path, "rb").read()); geo = dsk.Geometry(len(img))
        for n in names: assert dsk.delete(img, geo, dsk.cpm_name(n))
        open(path, "wb").write(img)
    return edit
def add(name, content, *gone):
    def edit(path):
        if gone: remove(*gone)(path)
        img = bytearray(open(path, "rb").read()); geo = dsk.Geometry(len(img))
        size = content if isinstance(content, int) else None
        if size is not None:            # leave that many blocks free
            free = geo.total_blocks - len(dsk.used_blocks(img, geo)); data = bytes((free - size) * 2048)
        else: data = content
        dsk.add_file(img, geo, data, dsk.cpm_name(name)); open(path, "wb").write(img)
    return edit
def protect(path): os.chmod(path, stat.S_IREAD)

def t_format():
    a, b = on_disk(os.path.join(ROOT, "build", "work.dsk"), b"LEVELS  DAT"), open(os.path.join(ROOT, "build", "data", "LEVELS.DAT"), "rb").read()
    report("format, the image reader agrees", a == b, f"{len(a)} and {len(b)} bytes")
def t_menu():
    s = ["MENU", at_screen(1), "wait:10", "snap", *key("up"), peek("menu_at", 1), *key("down"), *key("down"), peek("menu_at", 1), "snap", *key("space"), at_screen(4), "wait:5", "snap",
         *key("space", 40), "snap", *key("space"), at_screen(1), peek("menu_at", 1), *key("down"), *key("down"), peek("menu_at", 1), *key("up"), *key("up"), *key("space"), at_screen(3), "wait:5", "snap",
         *key("right"), peek("level_no", 1), *key("space"), peek("where", 1), *key("bryt"), at_screen(1), peek("level_no", 1), *key("bryt", 100), "snap"]
    p, f = mame("fmenu", s); v = [x[0] for x in p]
    report("menu, up and down", v[:4] == [0, 2, 2, 3], str(v[:4]))
    report("menu, a locked level cannot be chosen", v[4:7] == [1, 3, 0], f"level {v[4] + 1} marked, still on screen {v[5]}, then level {v[6] + 1}")
    report("menu, BRYT leaves", RGB[3] not in screen(f[-1])[226], "back at the prompt")
def beach_fits(scr):
    """The beach under a page against its picture with the eight walkers on it, for
    each step of their way: the best step and its wrong pixels (stars left out). The
    picture may be taken while they move: a pixel may also be as in the next step."""
    pic = data("beachpic.bin"); best = (0, 9999); wants = []
    def frame(k, p):                                            # as in gfx/page.asm; k = 8 for the first
        return 20 - p if p < 3 else 59 if p == 103 else 18 + p - 100 if p >= 100 else (0, 47, 0, 41, 0, 0, 51, 0)[k - 1] + (p & 1)
    still = sum(scr[188 + y][x] != RGB[pic[y * 256 + x]] and scr[188 + y][x] not in (RGB[2], RGB[13]) for y in [*range(29), *range(39, 47)] for x in range(256))
    for way in range(104):
        want = [list(pic[y * 256:y * 256 + 256]) for y in range(29, 39)]
        for i in range(8):
            p = (way + 13 * i) % 104; n = frame(8 - i, p); at = n // 6 * 256 + n % 6 * 40
            for j in range(10):
                for q in range(8):
                    b = SPRITES[at + j * 4 + q // 2]; c = b >> 4 if q & 1 else b & 15
                    if c: want[j][(10 + p) * 2 + q] = c
        wants.append(want)
    for way in range(104):
        a, b = wants[way], wants[(way + 1) % 104]
        bad = still + sum(scr[217 + j][x] not in (RGB[a[j][x]], RGB[b[j][x]]) for j in range(10) for x in range(256))
        if bad < best[1]: best = (way, bad)
    return best
def t_pages():
    """Every page has the beach under it, whole."""
    s = ["MENU", at_screen(1), "wait:15", *key("down"), *key("space"), at_screen(3), "wait:20", "snap", *key("right", 30), "snap", *key("bryt"), at_screen(1), "wait:15", *key("down"), *key("space"), at_screen(4), "wait:20", "snap", *key("bryt"), at_screen(1), "wait:15", *key("up"), *key("up"),
         *key("space"), at_screen(2), "wait:20", "snap", *START, "wait:20", poke("seconds", 1, 0), over, "wait:60", "snap"]
    p, f = mame("fpages", s); fits = [beach_fits(screen(x)) for x in f]
    report("pages, the beach under each", len(f) == 5 and all(b == 0 for _, b in fits), f"wrong pixels {[b for _, b in fits]}")
    a, b = (screen(x) for x in f[:2]); at = lambda scr, col: any(px != RGB[12] for r in scr[46:56] for px in r[col:col + 8])
    report("pages, a crab marks the chosen level", at(a, 8) and not at(a, 32) and at(b, 32) and not at(b, 8), "it moves from 1 to 2")
def t_title():
    """The title picture, every pixel; and the menu's crabs, which march."""
    work = os.path.join(ROOT, "build", "work.dsk"); want = data("title.bin")
    p, f = mame("ftitle", ["MENU", at_screen(6), "wait:5", "snap", *key("space"), at_screen(1), "wait:10", *["wait:3;snap"] * 12, "wait:5", *key("down"), "snap"], work)
    scr = screen(f[0]); bad = sum(scr[i // 256][i % 256] != RGB[c] for i, c in enumerate(want)); report("title, the picture", bad == 0, f"{bad} wrong pixels")
    m = [screen(x) for x in f[1:13]]; fits = [beach_fits(x) for x in m]; ways = {w for w, _ in fits}
    report("menu, the crabs walk on the beach", all(b == 0 for _, b in fits) and len(ways) > 2, f"steps {sorted(ways)}, wrong pixels {[b for _, b in fits]}")
    last = screen(f[13]); report("menu, the crab moves to the next line", all(px == RGB[12] for r in last[86:97] for px in r[80:88]) and any(px != RGB[12] for r in last[102:112] for px in r[80:88]), "only at the chosen one")
    p, _ = mame("ftitle2", ["MENU", "wait:165", "hold:Y1|#10|25", at_screen(1), "wait:30", peek("where", 1), peek("tiles_of", 1), SPACE, at_screen(2), "wait:12", *START, peek("phase", 1), peek("tiles_of", 1)], work)
    report("title, space cuts it short", [x[0] for x in p] == [1, 0, 1, 1], f"{[x[0] for x in p]}: the menu stays, and the game starts")
def t_keys():
    """A long press is one press, in the menu and in the game (P)."""
    s = ["MENU", at_screen(1), "wait:10"]
    for i in range(12): s += ["hold:%s|%d" % (KEY[("down", "up")[i % 2]], 30 + i), "wait:45", peek("menu_at", 1)]
    s += ["wait:10", SPACE, at_screen(2), "wait:12", *START, "wait:20"]
    for i in range(12): s += ["hold:Y7|#02|%d" % (30 + i), "wait:45", peek("paused", 1)]
    p, _ = mame("fkeys", s); v = [x[0] for x in p]
    report("keys, one press counts once", v[:12] == [1, 0] * 6 and v[12:] == [1, 0] * 6, f"menu {v[:12]}, pause {v[12:]}")
def t_save():
    # win level 1, look at the result, go back to the menu and leave the game
    s = ["INTRO", *script(SOLUTION), *START, over, "wait:30", "snap", *STAT, *key("bryt"), at_screen(1), "wait:10", *key("bryt", 150)]
    p, f = mame("fsave1", s); sv = on_disk(image("fsave1"), b"KRABBE  SAV")
    report("save, after a win", p[1][0] == 2 and p[2][0] == 96 and p[4][0] == 0, f"{p[1][0]} open, best {p[2][0] - 1} %")
    report("save, on the disk", sv is not None and sv[:5] == b"KG1\0\2" and sv[8] == 96, "missing" if sv is None else sv[:12].hex(" "))
    # another session with that disk
    s = ["MENU", at_screen(1), "wait:5", *STAT, *key("down"), *key("space"), at_screen(3), "wait:5", "snap", *key("left"), "snap", *key("space"), at_screen(2), peek("lv_crabs", 1), *key("right"), at_screen(2), "wait:12",
         peek("lv_crabs", 1), *key("bryt"), at_screen(1)]
    p, f = mame("fsave2", s, image("fsave1"))
    report("save, there next time", p[1][0] == 2 and p[2][0] == 96 and p[3][0] == 1, f"{p[1][0]} open, best {p[2][0] - 1} %, begins with level {p[3][0] + 1}")
    report("save, both levels open", p[5][0] == 20 and p[6][0] == 10, f"{p[5][0]} and {p[6][0]} crabs")
    # a worse result must not replace the better one; losing opens nothing
    s = ["INTRO", *key("left"), at_screen(2), "wait:12", *script(SOLUTION), *START, *stop_at(300), poke("n_home", 0), poke("n_dead", 0), poke("t_stop", 0, 0), poke("t_halted", 0),
         "until:%X:01:3000" % SYM["n_home"], poke("lv_save", 10), poke("seconds", 1, 0), over, "wait:30", *STAT, peek("won", 1)]
    p, f = mame("fsave3", s, image("fsave1"))
    report("save, a worse result is not kept", p[2][0] == 96, f"best {p[2][0] - 1} %")
def save_file(opened, *best):
    d = bytearray(b"KG1\0" + bytes([opened, 0, 0, 0]) + bytes(best)).ljust(127, b"\0"); c = 0x55
    for b in d: c = ((c << 1 | c >> 7) + b) & 255
    d.append(c); return d
def t_forty():
    """A full pack: 40 levels, a file of 85 KB in several directory entries."""
    two = data("LEVELS.DAT"); a, b = two[:2176], two[2176:4352]
    pack = [bytearray(b if i % 2 else a) for i in range(39)] + [bytearray(a)]
    for i, l in enumerate(pack): l[25] = 21 + i     # per cent to save: tells them apart
    def edit(path):
        add("LEVELS.DAT", b"".join(pack), "LEVELS.DAT")(path); add("KRABBE.SAV", bytes(save_file(40, *[61 + i for i in range(35)])))(path)
    s = ["MENU", at_screen(1), "wait:5", peek("n_levels", 1), peek("level_no", 1), *key("down"), *key("space"), at_screen(3), "wait:5", "snap", *key("right"), peek("level_no", 1), *key("up"), peek("level_no", 1),
         *key("space"), at_screen(2), "wait:12", peek("lv_save", 1), *key("right"), at_screen(2), "wait:12", peek("lv_save", 1), *key("bryt"), at_screen(1), "wait:5", *key("space"), at_screen(3), "wait:5", *key("left"), *key("down"), "snap",
         *key("space"), at_screen(2), "wait:12", peek("lv_save", 1), *script(SOLUTION), *START, over, "wait:60", "snap", peek("won", 1), peek("more", 1), peek("sv_best", 40), peek("sv_opened", 1), peek(0xA800, 2048)]
    p, f = mame("fforty", s, None, edit); v = [x[0] for x in p]
    report("40 levels, counted, begins with the last", v[:2] == [40, 39], f"{v[0]} levels, begins with {v[1] + 1}")
    report("40 levels, the arrows", v[2:4] == [39, 29], f"right from 40: {v[2] + 1}, up: {v[3] + 1}")
    report("40 levels, the right ones are read", v[4:7] == [50, 51, 60], f"30, 31 and 40: {v[4:7]}")
    report("40 levels, the last is won", v[7:9] == [1, 0] and p[9][39] == 96 and p[9][34] == 95 and v[10] == 40, f"best {p[9][39] - 1} %, {v[10]} open")
    whole = bytes(x & 127 for x in p[11]); same = sum(x == y for x, y in zip(whole, pack[39][128:]))
    report("40 levels, the map of the last", same > 2000, f"{same} of 2048 cells as in the file (the rest was dug or built)")
def t_bad():
    good = save_file(2, 96); worse = bytearray(good); worse[4] = 40
    look = ["MENU", at_screen(1), *STAT]
    p, _ = mame("fbad1", look, None, add("KRABBE.SAV", bytes(good))); q, _ = mame("fbad2", look, None, add("KRABBE.SAV", bytes(worse)))
    report("save, a good file made here", p[1][0] == 2, f"{p[1][0]} open"); report("save, a damaged file: a new player", q[1][0] == 1 and q[2] == bytes(3), f"{q[1][0]} open")
def imd(bad, *files):
    """The disk with these files on it, as an IMD image. That format can say that a
    sector cannot be read: the first one of the file `bad`."""
    def edit(path):
        for n, content in files: add(n, content)(path)
        img = open(path, "rb").read(); geo = dsk.Geometry(len(img)); where = None
        if bad:
            block = [dsk.alloc_map(geo, e)[0] for _, _, e in dsk.entries(img, geo) if dsk.live(e) and e[1:12] == dsk.cpm_name(bad)][0]
            where = geo.phys(geo.block_off(block)) // 512
        out = bytearray(b"IMD 1.18: 01/01/2026 00:00:00\r\n\x1a")
        for t in range(80):
            out += bytes([5, t // 2, t % 2, 10, 2]) + bytes(range(1, 11))
            for s in range(t * 10, t * 10 + 10): out += bytes([5 if s == where else 1]) + img[s * 512: s * 512 + 512]
        open(path, "wb").write(out)
    return edit
def t_sector():
    """A sector of KRABBE.SAV cannot be read: that is no new player."""
    old = bytes(save_file(30, *[96] * 29)); boot = ["MENU", "wait:600", "post:krabbe\\n"]      # (this image starts slowly)
    p, _ = mame("fsect0", boot + [at_screen(1), "wait:5", *STAT], None, imd(None, ("KRABBE.SAV", old)))
    report("save, the image with sectors is good", p[1][0] == 30 and p[2][0] == 96, f"{p[1][0]} open")
    # try again: the same; then as if it could be read after all: from a copy of it
    s = boot + [at_screen(5), "wait:5", peek("fcb", 12), poke("where", 0), *key("space", 5), at_screen(5), "wait:5", peek("fcb", 12), poke("name_save", *b"KOPI    "), *key("space", 5), at_screen(1), "wait:5", *STAT]
    p, _ = mame("fsect1", s, None, imd("KRABBE.SAV", ("KRABBE.SAV", old), ("KOPI.SAV", old)))
    report("save, cannot be read, says so and tries again", p[0][1:12] == p[1][1:12] == b"KRABBE  SAV" and p[3][0] == 30 and p[4][0] == 96, f"screen 5 twice, then {p[3][0]} open")
def t_missing():
    s = ["MENU", at_screen(5), "wait:5", "snap", *key("space", 5), at_screen(5), "wait:5", *key("bryt", 150), "snap"]
    p, f = mame("fmiss1", s, None, remove("LEVELS.DAT"))
    report("missing LEVELS.DAT, says so, and BRYT leaves", RGB[4] in sum(screen(f[0])[64:80], []) and RGB[3] not in screen(f[1])[226], "screen 5, then the prompt")
    s = ["INTRO", *NEXT, SPACE, at_screen(5), "wait:5", "snap", peek("fcb", 12), *key("space", 5), at_screen(5), peek("tiles_of", 1)]
    p, f = mame("fmiss2", s, None, remove("TILES2.DAT"))
    report("missing TILES2.DAT, says so", p[0][1:12] == b"TILES2  DAT" and p[1][0] == 0, p[0][1:12].decode())
    p, _ = mame("fmiss3", ["MENU", at_screen(1), peek("n_levels", 1)], None, add("LEVELS.DAT", data("LEVELS.DAT")[:2176 + 512], "LEVELS.DAT"))
    report("half a level at the end is not counted", p[0][0] == 1, f"{p[0][0]} level")
def lost(name, edit, what):
    s = ["INTRO", *script(SOLUTION), *START, over, "wait:60", "snap", *STAT, *key("space"), at_screen(2), "wait:12", peek("level_no", 1), poke("t_script", 0, 0), poke("t_free", 0), *START, "wait:100", peek("steps", 2)]
    p, f = mame(name, s, None, edit)
    red = sum(px == RGB[4] for r in screen(f[0])[154:174] for px in r)
    report(what, p[4][0] == 1 and red > 200 and p[5][0] == 1 and word(p[6]) > 5, f"failed {p[4][0]}, {red} red pixels, then level {p[5][0] + 1} runs")
def t_retry():
    """The last save failed. The same result again is nothing new, but must be written."""
    s = ["INTRO", poke("sv_best", 96), poke("sv_opened", 2), poke("save_failed", 1), *script(SOLUTION), *START, over, "wait:60", *STAT]
    p, _ = mame("fretry", s); sv = on_disk(image("fretry"), b"KRABBE  SAV")
    report("save, tried again after a failure", sv is not None and sv[8] == 96 and p[4][0] == 0, "not written" if sv is None else f"best {sv[8] - 1} % on the disk")
def t_full(): lost("ffull", add("FYLL.DAT", 0), "full disk, says so and goes on")
def t_locked(): lost("flocked", protect, "write protected disk, says so and goes on")
def t_again():
    s = ["INTRO", *key("bryt"), at_screen(1), *key("bryt", 150), "post:kat\\n", "wait:200", "snap", poke("where", 0), "post:krabbe\\n", at_screen(1), "wait:3", SPACE, at_screen(2), "wait:12", *START, peek("phase", 1)]
    p, f = mame("fagain", s); report("leave, KAT, and start again", p[-1][0] == 1, "runs")
def t_time():
    """Frames from the space bar to the running level, and for a restart of it."""
    s = ["INTRO", SPACE, "until:%X:01:2500" % SYM["phase"], "wait:20", *key("bryt"), at_screen(1), *key("space", 1), at_screen(2), "wait:12", SPACE, "until:%X:01:2500" % SYM["phase"]]
    mame("ftime", s); t = [int(m) for m in re.findall(r"^until \w+ = \w+\D*(\d+)", open(os.path.join(OUT, "ftime", "log.txt"), encoding="utf-8", errors="replace").read(), re.M)][1:]     # (the first is CP/M starting)
    if len(t) != 6: raise SystemExit(f"{len(t)} times, not 6")
    report("time", t[2] < 300 and t[5] < 100, f"program to menu {t[0] / HZ:.1f} s, level numbers {t[1] / HZ:.1f} s, map and tiles {t[2] / HZ:.1f} s; the same level again {t[5] / HZ:.1f} s")

if __name__ == "__main__":
    want = sys.argv[1] if len(sys.argv) > 1 else ""
    tests = [(n, f) for n, f in list(globals().items()) if n.startswith("t_") and want in n]
    def go(t):
        try: t[1]()
        except (SystemExit, Exception) as e: report(t[0], False, f"{type(e).__name__}: {e}")
    with ThreadPoolExecutor(int(os.getenv("TIKI_JOBS", 8))) as pool: list(pool.map(go, tests))
    print(f"{sum(results)} of {len(results)} passed"); sys.exit(not all(results))
