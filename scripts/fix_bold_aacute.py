#!/usr/bin/env python3
"""Repair `aacute` in Bold masters Serie1.5 / 2 / 2.5 / 3.

In the original OTFs the base `a` inside `aacute` is a shrunken, displaced copy of the real `a` (Serie1 is
fine; the drift grows towards Serie3; the repository's "Serie3 ... a corregidos" TTF fixes it for Serie3
only). Fix: base contours := the master's own `a`; accent contour keeps its shape and is re-centred using the
accent offset that `eacute` and `oacute` show in the same master.
Usage: fix_bold_aacute.py SOURCES_DIR [--check]
"""
import sys, os, copy
import ufoLib2

def cbounds(c):
    b = c.getBounds(); return b.xMin, b.yMin, b.xMax, b.yMax

def accent_offset(font, base):
    """x offset between accent centre and base-letter centre in precomposed `base`+acute (accent = highest contour)."""
    g = font[base]; acc = max(g.contours, key=lambda c: cbounds(c)[1])
    others = [c for c in g.contours if c is not acc]
    bx0 = min(cbounds(c)[0] for c in others); bx1 = max(cbounds(c)[2] for c in others)
    a = cbounds(acc)
    return (a[0] + a[2]) / 2 - (bx0 + bx1) / 2

def main(src, check=False):
    for n in ("Serie1", "Serie1.5", "Serie2", "Serie2.5", "Serie3"):
        path = os.path.join(src, f"Mexico-{n}.ufo"); f = ufoLib2.Font.open(path)
        ref = (accent_offset(f, "eacute") + accent_offset(f, "oacute")) / 2
        g, a = f["aacute"], f["a"]
        acc = max(g.contours, key=lambda c: cbounds(c)[1])
        cur = accent_offset(f, "aacute")
        base_b = max(cbounds(c)[2] for c in g.contours if c is not acc) - min(cbounds(c)[0] for c in g.contours if c is not acc)
        ok_base = abs(base_b - (a.getBounds(f).xMax - a.getBounds(f).xMin)) < 2
        print(f"{n:9s} base-matches-a={ok_base!s:5s} accent offset: aacute={cur:6.1f}  e/o reference={ref:6.1f}")
        if check or (n == "Serie1" and ok_base): continue
        idx = [i for i, c in enumerate(g.contours) if c is acc][0]
        a_centre = (a.getBounds(f).xMin + a.getBounds(f).xMax) / 2
        new_contours = []
        base_iter = iter(copy.deepcopy(list(a.contours)))
        for i, c in enumerate(g.contours):
            if i == idx:
                nc = copy.deepcopy(c); x0, _, x1, _ = cbounds(c); shift = a_centre + ref - (x0 + x1) / 2
                for p in nc.points: p.x += shift
                new_contours.append(nc)
            else:
                new_contours.append(next(base_iter))
        g.clearContours()
        for c in new_contours: g.appendContour(c)
        f.save(path, overwrite=True)
        print("   repaired", n)

if __name__ == "__main__":
    main(sys.argv[1], "--check" in sys.argv)
