#!/usr/bin/env python3
"""Extend every master with the part of tm-Latin-MX that can be built from existing design:

* combining marks (U+0300.., generated from the family's own spacing accents, zero width, with anchors)
* `top` / `bottom` / `ogonek` anchors on base letters, measured per master from the outlines
* composite glyphs (UFO components) for every spec character that decomposes into base + supported marks
* modifier apostrophe U+02BC, saltillos U+A78B / U+A78C (first built from the quoteright; redrawn as the `!` stem by fix_dots_saltillo_istroke.py)
* barred letters U+0197 U+0268 U+0244 U+0289 (base outline + a bar sized per master; ɨ later given its dot by fix_dots_saltillo_istroke.py)
* a new features.fea (liga, ccmp); kerning stays in the UFO so it interpolates.

Everything is computed from each master's own outlines, so structure stays identical across masters.
Idempotent: glyphs it creates are rebuilt on every run.
Usage: build_charset.py SOURCES_DIR SPEC_PICKLE
"""
import sys, os, copy, pickle, unicodedata
import ufoLib2
from ufoLib2.objects import Anchor, Component, Contour, Point

NAMES = ["Serie1", "Serie1.5", "Serie2", "Serie2.5", "Serie3",
         "Serie4PA", "Serie4PB", "Serie4PC", "Serie4PD", "Serie4PE"]
EXTRA_TARGETS = {0x2BC: "uni02BC", 0xA78B: "Saltillo", 0xA78C: "saltillo",
                 0x268: "istroke", 0x289: "ubar", 0x244: "Ubar", 0x197: "Istroke"}
GAP_MARK_ON_MARK = 40      # stacking distance between marks (units)
MIN_SB = 40                # minimum sidebearing left beside a bar overhang
GAP_BELOW = 60             # distance of below-marks under the baseline overshoot

# cp: (glyph name, source spacing glyph, kind)
MARKS = {
    0x0300: ("gravecomb", "grave", "above"), 0x0301: ("acutecomb", "acute", "above"),
    0x0302: ("uni0302", "circumflex", "above"), 0x0303: ("tildecomb", "tilde", "above"),
    0x0304: ("uni0304", "macron", "above"), 0x0306: ("uni0306", "breve", "above"),
    0x0307: ("dotaccentcomb", "dotaccent", "above"), 0x0308: ("dieresiscomb", "dieresis", "above"),
    0x030A: ("uni030A", "ring", "above"), 0x030B: ("hungarumlautcomb", "hungarumlaut", "above"),
    0x030C: ("uni030C", "caron", "above"),
    0x0323: ("dotbelowcomb", "dotaccent", "below"), 0x0324: ("uni0324", "dieresis", "below"),
    0x0325: ("uni0325", "ring", "below"), 0x032C: ("uni032C", "caron", "below"),
    0x032D: ("uni032D", "circumflex", "below"), 0x032E: ("uni032E", "breve", "below"),
    0x0330: ("uni0330", "tilde", "below"), 0x0331: ("uni0331", "macron", "below"),
    0x0327: ("uni0327", "cedilla", "cedilla"), 0x0328: ("uni0328", "ogonek", "ogonek"),
}
ABOVE = [v[0] for v in MARKS.values() if v[2] == "above"]
BELOW = [v[0] for v in MARKS.values() if v[2] in ("below", "cedilla")]

def bounds(font, name):
    return font[name].getBounds(font)

def signed_area(contour):
    pts = [(p.x, p.y) for p in contour.points if p.type is not None]
    return sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts))) / 2

def fresh(font, name):
    if name in font: del font[name]
    return font.newGlyph(name)

def copy_contours(src, dst, dx=0, dy=0):
    for c in src.contours:
        n = Contour()
        for p in c.points:
            n.append(Point(p.x + dx, p.y + dy, type=p.type, smooth=p.smooth))
        dst.appendContour(n)

def build_master(font, target, glyph_for_cp):
    info = font.info
    cap, xh = info.capHeight, info.xHeight
    # ---- design-derived gaps between letter and accent (from the family's own Aacute / aacute)
    gapU = bounds(font, "acute")[1] + (bounds(font, "Aacute")[3] - bounds(font, "acute")[3]) - bounds(font, "A")[3]
    gapL = bounds(font, "acute")[1] + (bounds(font, "aacute")[3] - bounds(font, "acute")[3]) - bounds(font, "a")[3]

    # ---- 1. combining marks
    for cp, (gname, src, kind) in MARKS.items():
        g = fresh(font, gname); g.unicodes = [cp]; g.width = 0
        x0, y0, x1, y1 = bounds(font, src)
        xc = (x0 + x1) / 2
        if kind == "above":    dx, dy = -xc, -y0
        elif kind == "below":  dx, dy = -xc, -y1
        elif kind == "cedilla": dx, dy = -xc, -y1 + GAP_BELOW
        else:                  dx, dy = -(x0 + 0.25 * (x1 - x0)), -y1     # ogonek: attach near its top-left
        copy_contours(font[src], g, dx, dy)
        bx0, by0, bx1, by1 = g.getBounds(font)
        if kind == "above":
            g.anchors.append(Anchor(0, 0, name="_top")); g.anchors.append(Anchor(0, by1 + GAP_MARK_ON_MARK, name="top"))
        elif kind in ("below", "cedilla"):
            g.anchors.append(Anchor(0, 0, name="_bottom")); g.anchors.append(Anchor(0, by0 - GAP_MARK_ON_MARK, name="bottom"))
        else:
            g.anchors.append(Anchor(0, 0, name="_ogonek"))

    # ---- 2. anchors on plain base letters (+ dotlessi)
    bases = []
    for g in font:
        if g.name in [m[0] for m in MARKS.values()] or not g.unicodes or not g.contours: continue
        ch = chr(g.unicodes[0])
        if unicodedata.category(ch) not in ("Lu", "Ll") or len(unicodedata.normalize("NFD", ch)) != 1: continue
        if ord(ch) > 0x24F: continue
        bases.append(g.name)
    for name in bases:
        g = font[name]; g.anchors.clear()
        x0, y0, x1, y1 = bounds(font, name)
        upper = unicodedata.category(chr(g.unicodes[0])) == "Lu"
        gap = gapU if upper else gapL
        xc = (x0 + x1) / 2
        g.anchors.append(Anchor(xc, y1 + gap, name="top"))
        g.anchors.append(Anchor(xc, y0 - GAP_BELOW, name="bottom"))
        g.anchors.append(Anchor(x1 - 0.12 * (x1 - x0), min(y0, 0), name="ogonek"))

    # ---- 3. composites
    made = []
    for cp, gname in sorted(target.items()):
        if cp in MARKS or cp in glyph_for_cp.get("__skip", ()): continue
        ch = chr(cp); d = unicodedata.normalize("NFD", ch)
        if len(d) < 2: continue
        base_cp, marks = ord(d[0]), [ord(c) for c in d[1:]]
        if any(m not in MARKS for m in marks): continue
        has_above = any(MARKS[m][2] == "above" for m in marks)
        bname = "dotlessi" if (base_cp == 0x69 and has_above) else glyph_for_cp.get(base_cp)
        if not bname or bname not in font or not font[bname].anchors: continue
        # skip glyphs that already exist with an outline (hand-drawn originals stay untouched)
        if cp in glyph_for_cp and glyph_for_cp[cp] in font: continue
        base = font[bname]
        att = {a.name: (a.x, a.y) for a in base.anchors}
        g = fresh(font, gname); g.unicodes = [cp]; g.width = base.width
        g.components.append(Component(bname))
        ok = True
        for m in marks:
            mname, _, kind = MARKS[m]; mg = font[mname]
            fam = "top" if kind == "above" else ("ogonek" if kind == "ogonek" else "bottom")
            if fam not in att: ok = False; break
            ma = {a.name: (a.x, a.y) for a in mg.anchors}
            ox, oy = att[fam][0] - ma["_" + fam][0], att[fam][1] - ma["_" + fam][1]
            g.components.append(Component(mname, transformation=(1, 0, 0, 1, ox, oy)))
            if fam in ma: att[fam] = (ma[fam][0] + ox, ma[fam][1] + oy)
        if not ok: del font[gname]; continue
        for a in base.anchors:
            if not any(m for m in marks if MARKS[m][2] == {"top": "above", "bottom": "below", "ogonek": "ogonek"}[a.name]):
                g.anchors.append(Anchor(a.x, a.y, name=a.name))
        made.append((gname, bname))

    # ---- 4. saltillo / modifier apostrophe (quoteright design)
    qr = font["quoteright"]; qb = bounds(font, "quoteright")
    for cp, gname, dy in ((0x2BC, "uni02BC", 0), (0xA78B, "Saltillo", 0), (0xA78C, "saltillo", xh - cap)):
        g = fresh(font, gname); g.unicodes = [cp]; g.width = qr.width
        copy_contours(qr, g, 0, dy); made.append((gname, "quoteright"))

    # ---- 5. barred letters
    hb = bounds(font, "hyphen"); bar_h = hb[3] - hb[1]
    for cp, gname, src, mid, ext_ratio in ((0x197, "Istroke", "I", cap / 2, 0.5), (0x268, "istroke", "dotlessi", xh / 2, 0.5),
                                         (0x244, "Ubar", "U", cap / 2, 0.0), (0x289, "ubar", "u", xh / 2, 0.0)):
        s = font[src]; x0, y0, x1, y1 = bounds(font, src)
        g = fresh(font, gname); g.unicodes = [cp]
        ext = ext_ratio * (x1 - x0) if ext_ratio else 0.06 * (x1 - x0)
        lsb, rsb = x0, s.width - x1
        extra = max(0.0, ext + MIN_SB - min(lsb, rsb))        # widen so the bar overhang keeps MIN_SB of air
        copy_contours(s, g, extra, 0)
        g.width = round(s.width + 2 * extra)
        rect = [(x0 + extra - ext, mid - bar_h / 2), (x1 + extra + ext, mid - bar_h / 2),
                (x1 + extra + ext, mid + bar_h / 2), (x0 + extra - ext, mid + bar_h / 2)]
        outer = max(s.contours, key=lambda c: abs(signed_area(c)))
        want_pos = signed_area(outer) > 0
        pos = sum(rect[i][0] * rect[(i + 1) % 4][1] - rect[(i + 1) % 4][0] * rect[i][1] for i in range(4)) > 0
        if pos != want_pos: rect.reverse()
        c = Contour()
        for x, y in rect: c.append(Point(round(x), round(y), type="line"))
        g.appendContour(c)
        for a in s.anchors: g.anchors.append(Anchor(a.x + extra, a.y, name=a.name))
        made.append((gname, src))
    return made, gapU, gapL

FEA = """languagesystem DFLT dflt;
languagesystem latn dflt;

@MarkAbove = [%(above)s];
@MarkBelow = [%(below)s];

feature ccmp {
    # an i carrying a mark above loses its dot (otherwise the mark would sit on top of the dot)
    sub i' @MarkAbove by dotlessi;
    sub i' @MarkBelow @MarkAbove by dotlessi;
} ccmp;

feature liga {
    sub f l by fl;
    sub f i by fi;
} liga;
"""

def main(src_dir, spec_pickle):
    global target
    names, uni, _ = pickle.load(open(spec_pickle, "rb"))
    target = {cp: n for n, cp in uni.items()}
    for cp, n in EXTRA_TARGETS.items(): target.setdefault(cp, n)
    # vowels with macron (Nahuatl), tilde (nasalised: Purepecha, Otomi...), dot below (Mixtec, Zapotec)
    from glyphsLib.glyphdata import get_glyph
    for base in "aeiouAEIOU":
        for mark in ("\u0304", "\u0303", "\u0323"):
            c = unicodedata.normalize("NFC", base + mark)
            if len(c) == 1:
                from fontTools.agl import UV2AGL
                _suffix = {0x1EA0: "Adotbelow", 0x1EA1: "adotbelow", 0x1EB8: "Edotbelow", 0x1EB9: "edotbelow", 0x1EBC: "Etilde",
                           0x1ECA: "Idotbelow", 0x1ECB: "idotbelow", 0x1ECC: "Odotbelow", 0x1ECD: "odotbelow",
                           0x1EE4: "Udotbelow", 0x1EE5: "udotbelow"}
                nm = UV2AGL.get(ord(c)) or _suffix.get(ord(c)) or f"uni{ord(c):04X}"
                target.setdefault(ord(c), nm)
    report = None
    for n in NAMES:
        path = os.path.join(src_dir, f"Mexico-{n}.ufo")
        font = ufoLib2.Font.open(path)
        # cp -> existing glyph name, taken before creating anything new (hand-drawn originals win)
        existing = {u: g.name for g in font for u in g.unicodes if g.contours or g.components}
        gmap = dict(existing); gmap["__skip"] = set()
        for g in list(font):
            if g.name in {m[0] for m in MARKS.values()} | set(target.values()) and g.unicodes and g.unicodes[0] not in existing: pass
        made, gu, gl = build_master(font, target, gmap)
        # kern-group membership: new letters join the kern groups of their base glyph
        for gname, bname in made:
            for gr, members in font.groups.items():
                if gr.startswith(("public.kern1.", "public.kern2.")) and bname in members and gname not in members:
                    members.append(gname)
        font.features.text = FEA % {"above": " ".join(ABOVE), "below": " ".join(BELOW)}
        # glyph order: existing order, then new glyphs in codepoint order
        order = [g for g in font.glyphOrder if g in font]
        order += [g.name for g in sorted(font, key=lambda g: (g.unicodes[0] if g.unicodes else 1 << 30, g.name)) if g.name not in order]
        font.glyphOrder = order
        font.save(path, overwrite=True)
        if report is None: report = made
        print(f"{n:9s} glyphs={len(font):4d}  gapU={gu:.0f} gapL={gl:.0f}  composites+designs={len(made)}")
    print("built:", " ".join(chr(target[c]) if False else g for g, _ in report[:200]))

if __name__ == "__main__":
    main(*sys.argv[1:3])
