#!/usr/bin/env python3
"""Rebalance the digit 5, which was top-heavy (big head, small bowl).

In every master the 5 is the same 31-node contour: stem + flag + bar (nodes 13-18) and the bowl (0-12, 19-30).  The bowl is made
larger at the expense of the head: the upper part of the bowl (outer top 7-12, inner top 19-22, and the foot of the flag 17-18) moves up
by `up`, so the flag is shorter and the bowl taller, and the bar's free end (nodes 14, 15) is pulled in by `cut`.
 Regular masters (stem < 125): up 30, cut 24;  Bold masters: up 18, cut 26.
Marked in the font lib so it is applied once.  Usage: fix_five_balance.py SOURCES_DIR
"""
import sys, glob, os
import ufoLib2
KEY = "org.tipografiamexico.five-balanced"


def balance(font):
    if font.lib.get(KEY): return False
    g = font["five"]; pts = g.contours[0].points
    assert len(pts) == 31, len(pts)
    stem = font["I"].getBounds(font); sw = stem.xMax - stem.xMin
    up, cut = (30.0, 24.0) if sw < 125 else (18.0, 26.0)
    for i in (8, 9, 10, 11, 12, 19, 20, 21, 22, 17, 18): pts[i].y += up
    pts[7].y += 0.55 * up; pts[23].y += 0.35 * up; pts[6].y += 0.1 * up
    for i in (14, 15): pts[i].x -= cut
    font.lib[KEY] = True
    return True


if __name__ == "__main__":
    for p in sorted(glob.glob(os.path.join(sys.argv[1], "Mexico-*.ufo"))):
        f = ufoLib2.Font.open(p); ch = balance(f)
        if ch: f.save(overwrite=True)
        print(os.path.basename(p), "balanced" if ch else "already balanced")
