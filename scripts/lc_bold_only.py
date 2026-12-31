#!/usr/bin/env python3
"""Regular-side versions of the glyphs the upstream fonts only drew in the Bold series (ß, þ, π).

Each Regular master gets the drawing of its Bold counterpart (same width position: Serie1<->4PA, 1.5<->4PB,
2<->4PC, 2.5<->4PD, 3<->4PE) lightened with the stem-keeping warp: x is scaled by the ratio of the masters' `o` widths,
vertical strokes thin by the difference of stems, horizontal strokes by the difference of hairlines.  Node structure
is copied from the Bold drawing, so the pair interpolates."""
from lc_engine import *

PAIRS = {"Serie4PA": "Serie1", "Serie4PB": "Serie1.5", "Serie4PC": "Serie2", "Serie4PD": "Serie2.5", "Serie4PE": "Serie3"}
GLYPHS = ["germandbls", "thorn", "pi"]


def lighten(masters):
    for reg, bold in PAIRS.items():
        fr, fb = masters[reg], masters[bold]
        Mr, Mb = Metrics(fr), Metrics(fb)
        sx = fr["o"].width / fb["o"].width
        for n in GLYPHS:
            if n not in fb: continue
            g = fb[n]
            src = outline(fb, n)
            dx = (Mr.S - Mb.S * sx) / 2
            dy = (Mr.Hh - Mb.Hh) / 2
            cs = warp(src, Mb.sign, None, sx, 0, dx, dy)
            uni = list(g.unicodes)
            width = round(g.width * sx)
            write(fr, n, cs, width, uni, [(a.name, a.x * sx, a.y) for a in g.anchors], gen=False)
            join_groups(fr, n, "p" if n == "thorn" else ("n" if n == "pi" else "s"))
