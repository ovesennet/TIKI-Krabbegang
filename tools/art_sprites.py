"""art_sprites.py - the hermit crabs and the skill icons, drawn by hand.

A crab is 8x10 pixels with its feet on the last row. TIKI pixels are a third
wider than high. Its shell has a whorl (p) on cream (s); a climber's shell is
yellow and brown, a glider's blue and teal, and one with both yellow and teal.
"""
K = {".": 0, "s": 9, "p": 10, "o": 4, "w": 13, "k": 12, "b": 11, "y": 8, "t": 6, "e": 5, "g": 3, "d": 2}

# walking: the shell bobs, and the legs reach and gather
WALK = [["........", "..sss...", ".spppsw.", "spsssp.k", "spspspoo", "spsppsoo", ".psssoo.", "..ooooo.", ".o.oo.o.", "o..o...o"],
        ["........", "........", "..sss..w", ".spppsw.", "spsssp.k", "spspspoo", "spsppsoo", ".pssooo.", "..ooooo.", "..oo.oo."]]
FALL = ["..sss..w", ".spppsw.", "spsssp.k", "spspspo.", "spsppsoo", ".psssoo.", "o.oooo.o", ".o.oo.o.", "o......o", "........"]
# standing guard, seen from the front with the claws up
STOP = [["oo....oo", "o.o..o.o", "oo.ss.oo", ".owssw..", "..kssk.o", "o.spps.o", "oosssso.", ".oooooo.", "o.oooo.o", "o.o..o.o"],
        ["........", "oo....oo", "o.osso.o", "oowsswoo", ".okssko.", "..spps..", ".ossssoo", "oooooooo", "o.oooo.o", "o.o..o.o"]]
# digging, seen from behind: the claws throw up what they loosen
DIG = [["........", "..ssss..", ".spppps.", ".spssps.", ".spspss.", "g.sppp.g", ".oossoo.", "oooooooo", "oo.oo.oo", "o......o"],
       ["g......g", "........", "..ssss..", ".spppps.", ".spssps.", ".spspss.", "..sppp..", "ooossooo", ".oooooo.", "..oooo.."]]
BUILD = [["........", "..sss...", ".spppsw.", "spsssp.k", "spspspoo", "spsppsoo", ".psssogg", "..ooooo.", ".o.oo.o.", "o..o..o."],
         ["........", "........", "..sss..w", ".spppsw.", "spsssp.k", "spspspo.", "spsppsoo", ".pssoooo", ".ooooogg", ".o.oo.bb"]]
# out of planks: empty claws
SHRUG = ["........", "o......o", "oo.ss.oo", ".owsswo.", "..kssk..", ".spssps.", ".ssppss.", ".oooooo.", ".o.oo.o.", "o..oo..o"]
SPLAT = [["........", "........", "........", "..ssss..", ".spppps.", "spsssspw", "spsppspk", "oooooooo", "oooooooo", "o.o..o.o"],
         ["........", "........", "s..o..p.", "........", ".p....s.", "...sp...", "o.s..p.o", ".sp..ss.", "oospsooo", "oooooooo"],
         [".s....p.", "........", "p......s", "........", "........", "........", "........", "........", "s.o..p.s", ".oos.oo."]]
# going in at the door: smaller and smaller
HOME = [["........", "..ssss..", ".spppps.", ".spssps.", ".spspss.", ".ssppps.", "..ssss..", ".oooooo.", ".o.oo.o.", ".o....o."],
        ["........", "........", "........", "..sss...", ".spppss.", ".spspss.", "..ssss..", "..oooo..", "..o..o..", "........"],
        ["........", "........", "........", "........", "...ss...", "..spps..", "...ss...", "..o..o..", "........", "........"]]
CLIMB = [["....oow.", "..ssook.", ".spppso.", "spsssooo", "spspsoo.", "spppsooo", ".ssssoo.", "...ooo..", "....oooo", "........"],
         ["....ow..", "...soook", "..sppso.", ".spssso.", "spspsooo", "sppppoo.", ".ssssooo", "...oooo.", "....oo..", "........"]]
# a glider under its jellyfish
GLIDE = [".tttttt.", "twtttttt", "tttttttt", "t.t..t.t", ".t.ss.t.", "..spps..", ".spssow.", ".sppook.", "..oooo..", ".o.oo.o."]
BORE = [["........", "..sss...", ".spppsw.", "spsssp.k", "spspsooo", "spsppooo", ".psssoo.", "..ooooo.", ".o.oo.o.", "o..o..o."],
        ["........", "........", "..sss..g", ".spppsw.", "spssspk.", "spspsoo.", "spsppooo", ".pssooo.", "..oooo.g", ".o.oo.o."]]
MINE = [["........", ".sss....", "spppsw..", "psssp.k.", "pspspo..", "psppsoo.", ".psssooo", "..ooo.oo", ".o.oo..o", "o..o...."],
        ["........", "........", ".sss....", "spppsw..", "psssp.k.", "pspspo..", "psppsoog", ".pssoooo", ".oooo.oo", "o..o..g."]]
BURST = [["y..oo..y", ".y.yy.y.", "..ywwy..", "oywwwwyo", "oywwwwyo", "..ywwy..", ".y.yy.y.", "y..oo..y", "..y..y..", ".o....o."],
         ["o..y...s", ".y....o.", "...oo...", ".oy..yo.", "y......p", ".o....y.", "..oyyo..", ".y....s.", "o......p", "s..y...o"],
         ["s......o", "........", "...y....", "p.......", ".......y", "........", "y......s", "........", ".s....p.", "...o...."]]
DROWN = [["........", "........", "..sss..w", ".spppsw.", "spsssp.k", "spspspoo", "tsppssot", "tttttttt", ".tttttt.", "tt.tt.tt"],
         ["........", "........", "........", "........", "..sss..o", ".spppso.", "tpssspt.", ".ttttttt", "tttttt..", ".tt..ttt"],
         ["........", "........", "...t....", "......t.", "..t.....", ".....t..", "........", ".tt..tt.", "t..tt..t", "..t..t.."]]
def flip(f): return [q[::-1] for q in f]
def both(f): return f + [flip(q) for q in f]
def shell(fs, s, p): return [[q.replace("s", s).replace("p", p) for q in f] for f in fs]
frames = (both(WALK) + both([FALL]) + STOP + DIG + both(BUILD) + [SHRUG] + SPLAT + HOME      # 0-20
          + both(CLIMB) + both([GLIDE]) + both(BORE) + both(MINE) + BURST + DROWN            # 21-40
          + shell(both(WALK) + both([FALL]), "y", "b") + shell(both(WALK), "t", "e")         # 41-50: climber, glider
          + shell(both(WALK), "y", "e"))                                                     # 51-54: both
if len(frames) > 60: raise SystemExit("frames 60-91 are made while the game runs")
for f in frames:
    if len(f) != 10 or any(len(r) != 8 for r in f): raise SystemExit("sprite is not 8x10: " + str(f))

# --- skill icons, keys 1-8, on the button's dark grey (.) ------------------------------------
KI = dict(K, b=11, g=2, S=3)
ICON = [
 ["gg...w..", "gg.osk..", "ggosppo.", "gg.spso.", "ggossso.", "gg.oo...", "ggo..o..", "gg......"],     # up a wall
 [".tttttt.", "twtttttt", "tttttttt", "t.t..t.t", ".t.ss.t.", "..spps..", "..ssss..", "..o..o.."],     # jellyfish
 ["y..y..y.", ".y.oo.y.", "..oyyo..", "yoywwyoy", "..oyyo..", ".y.oo.y.", "y..y..y.", "........"],     # a burst
 ["oo....oo", "o.o..o.o", "oo.ss.oo", ".owsswo.", "..kssk..", ".ospspo.", ".oooooo.", "o.o..o.o"],     # claws up
 ["......SS", "......bb", "....SSSS", "....bb..", "..SSSS..", "..bb....", "SSSS....", "bb......"],     # steps
 ["gggggggg", "gggggggg", "......gg", "ssoy..gg", "ssoyy.gg", "......gg", "gggggggg", "gggggggg"],     # straight in
 ["ss..gggg", "sso..ggg", ".ooy..gg", "g..yy..g", "gg..y...", "ggg.....", "gggg...g", "gggggggg"],     # at a slant
 ["gg.ss.gg", "gg.ss.gg", "gg.oo.gg", "gg.yy.gg", "gg.yy.gg", "gg....gg", "gg....gg", "gggggggg"]]     # straight down
