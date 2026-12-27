#!/usr/bin/env python3
"""release/run.py - the release disks (release.ps1), each in MAME in its own kind of drive.

  python tests/release/run.py [200, 400 or 800]

A disk must start the game by itself, read every tile set and the last level, keep a
win, leave for the prompt without starting again, and know the win the next time.
"""
import importlib.util, os, sys
os.environ["TIKI_PACK"] = "game"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "..", "tools")]
from tiki import *
import levels as game, sim
tryout = importlib.import_module("try")
_s = importlib.util.spec_from_file_location("dsk", os.path.join(ROOT, "tools", "dsk-addfile.py")); dsk = importlib.util.module_from_spec(_s); _s.loader.exec_module(dsk)
DRIVES = {"200": "525ssdd", "400": "525dd", "800": "525qd"}
N, BRYT = "hold:Y5|#08|8", "hold:Y1|#04|8"
def files(path):
    img = bytearray(open(path, "rb").read()); geo = dsk.Geometry(len(img))
    return {n.decode()[:8].strip() + "." + n.decode()[8:].strip(): dsk.read_file(img, geo, n) for n in dsk.catalog(img, geo)}
def t_disk(size):
    path = os.path.join(ROOT, "release", f"Krabbegang-{size}.dsk"); f = files(path); same = []
    want = {"KRABBE.COM": os.path.join(ROOT, "build", "KRABBE.COM")} | {n: os.path.join(ROOT, "build", "data", n) for n in os.listdir(os.path.join(ROOT, "build", "data")) if n.endswith(".DAT")}
    for n, p in want.items():
        d = open(p, "rb").read(); same.append(n in f and f[n][:len(d)] == d and len(f[n]) - len(d) < 128)
    report(f"{size} KB, the files", all(same) and set(f) == set(want) | {"KAT.COM"}, f"{sum(same)} of {len(want)} as built; on the disk: {' '.join(sorted(f))}")
    l1 = game_levels[0]; script = [v for a, c, k in tryout.play(l1, game.SOLVE[1]).log for v in (a & 255, a >> 8, c, k)] + [0, 0]
    run = "until:%X:01:3000" % SYM["phase"]; away = "until:%X:00:500" % SYM["phase"]; pack = data("LEVELS.DAT")
    look = [peek("level_no", 1), peek(0xA800, 2048), peek("tiles_of", 1), peek(0xB000, 4096)]
    s = ["MENU", at_screen(6), "wait:5", "snap", SPACE, at_screen(1), "wait:10", "snap", SPACE, at_screen(2), "wait:12", poke("t_free", 1), poke("t_script", *script), *START, "until:%X:02:9000" % SYM["phase"], "wait:150", peek("won", 1), peek("save_failed", 1),
         poke("t_script", 0, 0), poke("t_free", 0)]
    tour = (2, 3, 5, 18, 40)                        # Basalt, Jungle, Crater, Station; and the last
    for n in tour: s += [poke("level_no", n - 2), N, away, run, "wait:2", *look]
    s += [BRYT, at_screen(1), "wait:10", BRYT, "wait:400", "snap", "post:kat\\n", "wait:250", "snap"]
    p, pics = mame("r" + size, s, path, drive=DRIVES[size])
    title = screen(pics[0]); bad = sum(title[i // 256][i % 256] != RGB[c] for i, c in enumerate(data("title.bin")))
    report(f"{size} KB, starts by itself with the title", bad == 0, f"{bad} wrong pixels")
    report(f"{size} KB, a win is saved", p[0][0] == 1 and p[1][0] == 0, f"won {p[0][0]}, failed {p[1][0]}")
    good = []
    for i, n in enumerate(tour):
        no, cells, tset, tiles = p[2 + i * 4:6 + i * 4]; raw = pack[(n - 1) * 2176:n * 2176]
        good.append(no[0] == n - 1 and bytes(c & 127 for c in cells) == raw[128:] and tset[0] == raw[35] and tiles == SETS[raw[35]][0])
    report(f"{size} KB, levels and tiles", all(good), f"levels {tour}: {good.count(True)} right")
    a, b = screen(pics[2]), screen(pics[3]); report(f"{size} KB, leaves to the prompt, and KAT runs", RGB[3] not in a[226] and a != b, "does not start again")
    sv = files(os.path.join(OUT, "r" + size, "t.dsk")).get("KRABBE.SAV"); report(f"{size} KB, the save on the disk", sv is not None and sv[4] == 2 and sv[8] == 101, "missing" if sv is None else f"{sv[4]} open, best {sv[8] - 1} %")
    p, _ = mame("s" + size, ["MENU", at_screen(6), "wait:5", SPACE, at_screen(1), peek("sv_opened", 1), peek("sv_best", 1), peek("level_no", 1)], os.path.join(OUT, "r" + size, "t.dsk"), drive=DRIVES[size])
    report(f"{size} KB, knows it the next time", [x[0] for x in p] == [2, 101, 1], f"{p[0][0]} open, best {p[1][0] - 1} %, begins with level {p[2][0] + 1}")

if __name__ == "__main__":
    game_levels = sim.load(); want = sys.argv[1] if len(sys.argv) > 1 else ""
    def go(n):
        try: t_disk(n)
        except (SystemExit, Exception) as e: report(n + " KB", False, f"{type(e).__name__}: {e}")
    with ThreadPoolExecutor(3) as pool: list(pool.map(go, [n for n in DRIVES if want in n]))
    print(f"{sum(results)} of {len(results)} passed"); sys.exit(not all(results))
