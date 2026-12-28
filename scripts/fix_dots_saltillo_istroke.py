#!/usr/bin/env python3
"""Redraw three groups of glyphs in the UFO masters, from each master's own outlines.

1. Round dots.  The Bold masters had a SQUARE dot in `dotaccent`, `dotaccentcomb` and `dotbelowcomb` (the last one is what
   Ḥ ḥ Ḷ ḷ and every other dot-below letter carry).  The new Bold dot is the master's own `i` dot (a squircle) scaled by the
   ratio the Regular masters use between their accent dot and their `i` dot (measured on Serie4PC).  The node order and start
   point (right-middle, counter-clockwise) are those of the Regular dots, so the dots interpolate along wght without the
   square <-> round distortion.  The Regular masters are not touched.
2. Saltillos Ꞌ U+A78B / ꞌ U+A78C: no longer the quoteright.  They are the stem of the `!` without its dot: the exclam's tapered
   wedge (same taper angle, same node order), shortened, with a stroke width tied to the master's stem S.
   (ʼ U+02BC stays an apostrophe.)
3. ɨ U+0268 now carries the `i` dot (the same squircle).  The previous dotless drawing is kept as `istroke.dotless`, which
   `ccmp` substitutes when a mark above follows, exactly as `i` -> `dotlessi`.

Idempotent: always rebuilds from the masters' `i`, `exclam` and (for ɨ) `istroke.dotless`.
Usage: fix_dots_saltillo_istroke.py SOURCES_DIR
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ufoLib2
from ufoLib2.objects import Anchor, Contour, Point
import ast_compensation as C

SALT_TOP_W = 0.95          # saltillo stroke width at the top = this x the master's stem S
SALT_SB = 0.55             # saltillo sidebearing = this x S
SALT_H = {"Saltillo": (717.0, 300.0), "saltillo": (532.0, 235.0)}   # (top, height): cap and x-height versions
MARK_GAP = 40.0            # distance between a mark's own anchor and the mark (as in the Regular masters)
ASTURIAN_DOTBELOW = {"Hdotbelow", "hdotbelow", "Ldotbelow", "ldotbelow"}
BOLD = {"Serie1", "Serie1.5", "Serie2", "Serie2.5", "Serie3"}


def area(c):
    pts = c.points; n = len(pts)
    return sum(pts[i].x * pts[(i + 1) % n].y - pts[(i + 1) % n].x * pts[i].y for i in range(n)) / 2


def bbox(c):
    xs = [p.x for p in c.points]; ys = [p.y for p in c.points]
    return min(xs), min(ys), max(xs), max(ys)


def i_dot(font):
    dots = [c for c in font["i"].contours if len(c.points) == 12]
    assert len(dots) == 1, "expected exactly one 12-node dot in i"
    return dots[0]


def dot_from(c, kx, ky, cx, cy):
    """Copy of contour c scaled about its centre and moved so its centre sits at (cx, cy)."""
    x0, y0, x1, y1 = bbox(c); mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    out = Contour()
    for p in c.points:
        out.append(Point(round(cx + (p.x - mx) * kx), round(cy + (p.y - my) * ky), type=p.type, smooth=p.smooth))
    return out


def ratio_from_regular(src):
    f = ufoLib2.Font.open(os.path.join(src, "Mexico-Serie4PC.ufo"))
    d = i_dot(f); dw = bbox(d); mark = f["dotaccentcomb"].contours[0]; mb = bbox(mark)
    return (mb[2] - mb[0]) / (dw[2] - dw[0]), (mb[3] - mb[1]) / (dw[3] - dw[1])


def set_anchor(g, name, x, y):
    for a in g.anchors:
        if a.name == name: a.x, a.y = x, y; return
    g.anchors.append(Anchor(x, y, name=name))


def fix_dots(font, name, kx, ky):
    d = i_dot(font)
    # orientation / start point must match the Regular dots: counter-clockwise, first node = right-middle on-curve
    assert area(d) > 0 and d.points[0].type == "curve" and d.points[1].x == d.points[0].x, "unexpected i-dot structure"
    w = (bbox(d)[2] - bbox(d)[0]) * kx; h = (bbox(d)[3] - bbox(d)[1]) * ky
    for gname in ("dotbelowcomb", "dotaccentcomb", "dotaccent"):
        g = font[gname]
        if gname == "dotbelowcomb": cx, cy = 0, -h / 2
        elif gname == "dotaccentcomb": cx, cy = 0, h / 2
        else:                                                    # spacing accent: top 738 as in the Regular masters
            cx, cy = g.width / 2, 738 - h / 2
        g.clearContours(); g.appendContour(dot_from(d, kx, ky, cx, cy))
        if gname == "dotbelowcomb": set_anchor(g, "bottom", 0, -round(h + MARK_GAP))
        if gname == "dotaccentcomb": set_anchor(g, "top", 0, round(h + MARK_GAP))
    # composites that carry the dot-below: only Ḥ ḥ Ḷ ḷ (build_asturian.py) expose a `bottom` anchor; refresh it there
    # and make sure no other dot-below composite has one (all masters must have the same anchors)
    mb = {a.name: (a.x, a.y) for a in font["dotbelowcomb"].anchors}
    for g in font:
        for c in g.components:
            if c.baseGlyph != "dotbelowcomb": continue
            t = c.transformation
            if g.name in ASTURIAN_DOTBELOW: set_anchor(g, "bottom", t[4] + mb["bottom"][0], t[5] + mb["bottom"][1])
            else: g.anchors[:] = [a for a in g.anchors if a.name != "bottom"]
    return w, h


def fix_saltillo(font, S):
    ex = font["exclam"].contours[0]
    pts = [(p.x, p.y) for p in ex.points]                     # TR, TL, BL, BR of the "!" stem
    assert len(pts) == 4
    top_w = pts[0][0] - pts[1][0]; bot_w = pts[3][0] - pts[2][0]
    full_h = pts[0][1] - pts[3][1]; taper = (1 - bot_w / top_w)  # share of width lost over the full stem height
    for name, (top, h) in SALT_H.items():
        wt = SALT_TOP_W * S
        wb = wt * (1 - taper * h / full_h)
        sb = SALT_SB * S
        width = round(wt + 2 * sb); xc = width / 2
        g = font[name]; g.clearContours(); g.clearComponents()
        c = Contour()
        for (x, y) in ((xc + wt / 2, top), (xc - wt / 2, top), (xc - wb / 2, top - h), (xc + wb / 2, top - h)):
            c.append(Point(round(x), round(y), type="line"))
        g.appendContour(c); g.width = width


def fix_istroke(font, kx, ky):
    if "istroke.dotless" not in font:
        old = font["istroke"]
        n = font.newGlyph("istroke.dotless")
        for c in old.contours: n.appendContour(c.copy() if hasattr(c, "copy") else c)
        n.width = old.width
        for a in old.anchors: n.anchors.append(Anchor(a.x, a.y, name=a.name))
    base = font["istroke.dotless"]
    stem = max(base.contours, key=lambda c: bbox(c)[3] - bbox(c)[1])
    sb_ = bbox(stem); cx = (sb_[0] + sb_[2]) / 2
    d = i_dot(font); db = bbox(d)
    g = font["istroke"]; g.clearContours()
    g.appendContour(dot_from(d, 1.0, 1.0, cx, (db[1] + db[3]) / 2))      # the i's own dot, unscaled
    for c in base.contours: g.appendContour(c.copy() if hasattr(c, "copy") else c)
    g.width = base.width
    top_y = [a.y for a in font["i"].anchors if a.name == "top"][0]
    set_anchor(g, "top", cx, top_y)
    # features: ɨ loses its dot before a mark above, like i
    fea = font.features.text
    add = ["    sub istroke' @MarkAbove by istroke.dotless;", "    sub istroke' @MarkBelow @MarkAbove by istroke.dotless;"]
    if add[0] not in fea:
        key = "    sub i' @MarkBelow @MarkAbove by dotlessi;"
        assert key in fea
        font.features.text = fea.replace(key, key + "\n" + "\n".join(add))
    # kerning groups follow the drawing of ɨ (stem on both sides)
    for gr, members in font.groups.items():
        if "istroke" in members and "istroke.dotless" not in members: font.groups[gr] = list(members) + ["istroke.dotless"]
    order = list(font.glyphOrder)
    if "istroke.dotless" not in order:
        order.insert(order.index("istroke") + 1 if "istroke" in order else len(order), "istroke.dotless")
        font.glyphOrder = order


def main(src):
    kx, ky = ratio_from_regular(src)
    print(f"accent-dot / i-dot ratio from Serie4PC: kx={kx:.3f} ky={ky:.3f}")
    for n in C.NAMES:
        path = os.path.join(src, f"Mexico-{n}.ufo"); f = ufoLib2.Font.open(path)
        S = C.measure(f)["S"]
        msg = []
        if n in BOLD:
            w, h = fix_dots(f, n, kx, ky); msg.append(f"dot {w:.0f}x{h:.0f}")
        fix_saltillo(f, S); msg.append(f"saltillo S={S:.0f}")
        fix_istroke(f, kx, ky); msg.append("istroke+dot")
        f.save(path, overwrite=True); print(f"{n:9s} " + ", ".join(msg))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "sources")
