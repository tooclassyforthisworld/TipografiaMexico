#!/usr/bin/env python3
"""Give the ten digits one consistent height system in every master.

In the sources the digits had no common height: flat-topped `1` `4` stood at 710, `5` and `7` at 698 (20 units short of the
capitals), while the round digits spanned -11…-23 below the baseline and stopped at 717 on top, i.e. they carried the
overshoot at the bottom and none at the top.

Rule (per master, from that master's own `H` and `O`):
  * a flat top / flat bottom sits exactly on the cap height / baseline (H);
  * a round top / bottom overshoots by what `O` overshoots in that master (top: O.yMax − cap, bottom: O.yMin);
  * 1 4 5 7 have flat tops; 1 2 4 7 have flat bottoms; the rest are round on that side.
Each digit is mapped linearly in y from its present extremes to its targets (a vertical stretch of 1-3 %, x untouched), the same
map on every node, so all masters stay interpolation-compatible.  Idempotent.

Usage: fix_digit_heights.py SOURCES_DIR
"""
import sys, glob, os
import ufoLib2

DIGITS = "zero one two three four five six seven eight nine".split()
FLAT_TOP = {"one", "four", "five", "seven"}
FLAT_BOTTOM = {"one", "two", "four", "seven"}


def fix(font):
    cap = font["H"].getBounds(font).yMax
    ob = font["O"].getBounds(font)
    out = {}
    for n in DIGITS:
        g = font[n]; b = g.getBounds(font)
        tt = cap if n in FLAT_TOP else ob.yMax
        tb = 0.0 if n in FLAT_BOTTOM else ob.yMin
        if abs(b.yMax - tt) < 0.6 and abs(b.yMin - tb) < 0.6: continue
        k = (tt - tb) / (b.yMax - b.yMin)
        f_ = lambda y: tb + (y - b.yMin) * k
        for c in g.contours:
            for p in c.points: p.y = f_(p.y)
        for a in g.anchors: a.y = f_(a.y)
        out[n] = (round(b.yMin), round(b.yMax), round(tb), round(tt))
    return out


if __name__ == "__main__":
    src = sys.argv[1]
    for p in sorted(glob.glob(os.path.join(src, "Mexico-*.ufo"))):
        f = ufoLib2.Font.open(p); r = fix(f)
        if r: f.save(overwrite=True)
        print(os.path.basename(p), "adjusted" if r else "already consistent", r if r else "")
