#!/usr/bin/env python3
"""Align contour order, direction and start point of all masters, neighbour by neighbour.

Each master is aligned, in absolute font units, to its nearest neighbour in the design space, starting
from the default master (Serie4PC). Neighbours differ by tens of units, whereas a wrong start point
(e.g. 180 degrees on an 'O' or a '0') costs hundreds, so the choice is unambiguous even for nearly
symmetric shapes.  Glyphs whose contour count, point count or point-type sequence differ cannot be
fixed here; they are reported (handled by harmonize_masters.py / fix_glyph_gaps.py).

Usage: normalize_masters.py SOURCES_DIR
"""
import sys, os
import numpy as np
from scipy.optimize import linear_sum_assignment
import ufoLib2

DEFAULT = "Serie4PC"
CHAIN = [("Serie4PB", "Serie4PC"), ("Serie4PD", "Serie4PC"),
         ("Serie4PA", "Serie4PB"), ("Serie4PE", "Serie4PD"),
         ("Serie2", "Serie4PC"), ("Serie1.5", "Serie2"), ("Serie2.5", "Serie2"),
         ("Serie1", "Serie1.5"), ("Serie3", "Serie2.5")]
ALL = [DEFAULT] + [m for m, _ in CHAIN]

def signed_area(contour):
    pts = [(p.x, p.y) for p in contour.points if p.type is not None]
    return sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts))) / 2

def arr(c, xs=1.0):
    a = np.array([(p.x, p.y) for p in c.points], float); a[:, 0] *= xs; return a
def types(c): return [p.type for p in c.points]

def reverse_contour(contour):
    """Reverse a closed UFO contour, moving segment types to the new arrival points."""
    pts = list(contour.points); n = len(pts)
    on = [i for i, p in enumerate(pts) if p.type is not None]
    new_type = {i: pts[on[(k + 1) % len(on)]].type for k, i in enumerate(on)}
    rev = [type(pts[i])(x=pts[i].x, y=pts[i].y, type=new_type.get(i) if pts[i].type is not None else None,
                        smooth=pts[i].smooth, name=pts[i].name) for i in range(n - 1, -1, -1)]
    contour.clear()
    for p in rev: contour.append(p)

def rotate(contour, k):
    pts = list(contour.points); contour.clear()
    for p in pts[k:] + pts[:k]: contour.append(p)

def align_glyph(ref, g, xs=1.0):
    """Align glyph g to ref (any object with .contours). xs scales g's x before comparing."""
    rc, gc = list(ref.contours), list(g.contours)
    if len(rc) != len(gc): return "path_count", f"{len(rc)} vs {len(gc)}"
    if not rc: return "ok", ""
    n = len(rc); cost = np.full((n, n), 1e9)
    for i, r in enumerate(rc):
        for j, c in enumerate(gc):
            if len(c.points) == len(r.points):
                cost[i, j] = np.linalg.norm(arr(r).mean(0) - arr(c, xs).mean(0))
    rows, cols = linear_sum_assignment(cost)
    if any(cost[i, j] >= 1e9 for i, j in zip(rows, cols)): return "node_count", "point counts differ per contour"
    ordered = [gc[j] for i, j in sorted(zip(rows, cols))]
    g.clearContours()
    for c in ordered: g.appendContour(c)
    for r, c in zip(rc, ordered):
        if (signed_area(r) > 0) != (signed_area(c) > 0): reverse_contour(c)
        ra, tr, ca, ct = arr(r), types(r), arr(c, xs), types(c)
        best = None
        for k in range(len(ct)):
            if ct[k] is None or ct[k:] + ct[:k] != tr: continue
            d = np.linalg.norm(np.roll(ca, -k, axis=0) - ra)
            if best is None or d < best[0]: best = (d, k)
        if best is None: return "node_incompatibility", "point-type sequence differs"
        if best[1]: rotate(c, best[1])
    return "ok", ""

def main(src):
    F = {n: ufoLib2.Font.open(os.path.join(src, f"Mexico-{n}.ufo")) for n in ALL}
    report = {}
    for master, partner in CHAIN:
        f, p = F[master], F[partner]
        for name in list(f.keys()):
            if name not in p: report.setdefault(name, set()).add(f"{master}: not in {partner}"); continue
            st, _ = align_glyph(p[name], f[name])
            if st != "ok": report.setdefault(name, set()).add(f"{master}: {st}")
        for name in p.keys():
            if name not in f: report.setdefault(name, set()).add(f"{master}: missing")
    for n, f in F.items(): f.save(os.path.join(src, f"Mexico-{n}.ufo"), overwrite=True)
    print(f"{len(report)} glyphs not alignable automatically")
    for name in sorted(report): print(f"  {name:14s} {sorted(report[name])[:3]}")

if __name__ == "__main__":
    main(sys.argv[1])
