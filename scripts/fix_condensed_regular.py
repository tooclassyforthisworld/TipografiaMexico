#!/usr/bin/env python3
"""Two corrections to the condensed Regular masters, found on the word MÉXICO at wght 400 / wdth 90.8:

1. X was too narrow beside the other capitals.  Across Serie4PA…4PE the ink width of X fell from 1.10 × that of H to 0.98 ×
   (while in the Bold series it stays at 1.10).  In Serie4PD and Serie4PE it is brought to 1.05 × H.  The two diagonals
   keep their horizontal width (only their centre lines move apart) and the four inner vertices are scaled with the
   glyph, so the stroke weight does not change; left side bearing is kept and the advance grows by the same amount as the ink.
2. C → O (and the other round capitals) looked loose: C is open on that side, so the two bowls need less than the 81 units
   they get as plain sidebearings.  Pair kerning C → O Q G C Ò Ó Ô Õ Ö of  0 / 0 / -6 / -10 / -16  for 4PA / 4PB / 4PC / 4PD / 4PE.

Idempotent.  Usage: fix_condensed_regular.py SOURCES_DIR
"""
import sys, os
import ufoLib2

X_RATIO = {"Serie4PD": 1.05, "Serie4PE": 1.05}
KERN_CO = {"Serie4PC": -6, "Serie4PD": -10, "Serie4PE": -16}
RIGHT = ["O", "Q", "G", "C", "Ograve", "Oacute", "Ocircumflex", "Otilde", "Odieresis"]


def widen_x(f, ratio):
    g = f["X"]; bX = g.getBounds(f); bH = f["H"].getBounds(f)
    ink = bX.xMax - bX.xMin; target = ratio * (bH.xMax - bH.xMin)
    if ink >= target - 1.0: return None
    pts = [p for c in g.contours for p in c.points]
    c0 = (bX.xMin + bX.xMax) / 2
    ys0 = {round(p.y) for p in pts}; yb0 = min(ys0)
    row0 = sorted((p for p in pts if round(p.y) == yb0), key=lambda p: p.x)
    D = ((row0[2].x + row0[3].x) - (row0[0].x + row0[1].x)) / 2          # distance between the two foot centres
    k = 1 + (target - ink) / D                                           # ink grows by (k-1)*D: terminal widths are kept
    # terminals: points on y = 0 and y = top come in pairs; keep each pair's width, scale its centre
    ys = {round(p.y) for p in pts}; yb, yt = min(ys), max(ys)
    for y in (yb, yt):
        row = sorted((p for p in pts if round(p.y) == y), key=lambda p: p.x)
        assert len(row) == 4, (f.info.styleName, y, len(row))
        for a, b in ((row[0], row[1]), (row[2], row[3])):
            cx = (a.x + b.x) / 2; w = b.x - a.x; nc = c0 + (cx - c0) * k
            a.x, b.x = nc - w / 2, nc + w / 2
    for p in pts:
        if round(p.y) not in (yb, yt): p.x = c0 + (p.x - c0) * k
    nb = g.getBounds(f); dx = bX.xMin - nb.xMin
    for p in pts: p.x += dx
    nb = g.getBounds(f)
    rsb = g.width - bX.xMax
    for a in g.anchors: a.x = c0 + (a.x - c0) * 1.0 + (nb.xMin + nb.xMax) / 2 - (bX.xMin + bX.xMax) / 2
    g.width = round(nb.xMax + rsb)
    return round(ink), round(nb.xMax - nb.xMin)


def kern(f, v):
    n = 0
    for r in RIGHT:
        if r in f and ("C", r) not in [] and f.kerning.get(("C", r)) != v:
            f.kerning[("C", r)] = v; n += 1
    return n


if __name__ == "__main__":
    src = sys.argv[1]
    for m in ("Serie4PC", "Serie4PD", "Serie4PE"):
        p = os.path.join(src, f"Mexico-{m}.ufo"); f = ufoLib2.Font.open(p); ch = []
        if m in X_RATIO:
            r = widen_x(f, X_RATIO[m]);  ch.append(f"X ink {r[0]} -> {r[1]}" if r else "X ok")
        n = kern(f, KERN_CO[m]); ch.append(f"C-O kern {KERN_CO[m]} ({n} pairs set)")
        f.save(overwrite=True); print(m, "; ".join(ch))
