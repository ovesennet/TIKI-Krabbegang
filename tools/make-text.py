#!/usr/bin/env python3
"""make-text.py - src/text/tekst.txt (UTF-8) to build/data/text.inc.

Converts to the TIKI ROM font ([ \\ ] = ÆØÅ, { | } = æøå) and stops on any
letter the font lacks and on any text longer than its space.
"""
import os, re, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NO = dict(zip("ÆØÅæøå", "[\\]{|}"))
out = []
for n, line in enumerate(open(os.path.join(ROOT, "src", "text", "tekst.txt"), encoding="utf-8"), 1):
    line = line.rstrip("\r\n")
    if not line or line[0] == "#": continue
    m = re.match(r"(\w+)\s+(\d+) = ?(.*)$", line)
    if not m: raise SystemExit(f"tekst.txt line {n}: cannot read it")
    name, room, text = m[1], int(m[2]), m[3]
    if len(text) > room: raise SystemExit(f"tekst.txt line {n}: {len(text)} characters, room for {room}")
    for ch in text:
        if ch not in NO and (not 32 <= ord(ch) < 91): raise SystemExit(f"tekst.txt line {n}: no {ch!r} in the font")
    out.append(f"{name}:\n    defb " + ", ".join(str(ord(NO.get(c, c))) for c in text + "\0"))
# the version, at the bottom of the menu: the date of the build, year first
out.append("T_VERSJON:\n    defm " + time.strftime('"VERSION: %y.%m.%d"') + ", 0")
open(os.path.join(ROOT, "build", "data", "text.inc"), "w", newline="\n").write("\n".join(out) + "\n")
print(f"make-text: {len(out)} texts")
