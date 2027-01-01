#!/usr/bin/env python3
"""Combining marks, anchors and composite glyphs for the extended Latin coverage (see build_latin_coverage.py).

* new combining marks (hook above, double grave, inverted breve, horn, comma below / above, low line, ...) drawn from
  the family's own accents / punctuation;
* stacked-mark glyphs for Vietnamese (circumflex or breve + grave / acute / hook / tilde) with the side offsets
  typographers use, registered in ccmp so decomposed text gets the same arrangement as precomposed letters;
* top / bottom / ogonek / horn anchors on every base letter (measured per master);
* precomposed letters as UFO components (base + marks on anchors), dotless i / j when a mark replaces the dot.
"""
import unicodedata
from fontTools.agl import UV2AGL
from lc_engine import *
from lc_letters import Ctx, gname, finish, stem_at, hbar

GAP_MM = 40.0          # gap between stacked marks
GAP_BELOW = 60.0
MIN_SB = 40.0

# cp: (glyph name, source spacing glyph, kind) -- kind: above / below / cedilla / ogonek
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
# new marks: cp -> (name, kind) ; drawn by new_marks()
NEW_MARKS = {0x0309: ("hookabovecomb", "above"), 0x030F: ("uni030F", "above"), 0x0311: ("uni0311", "above"),
             0x031B: ("uni031B", "horn"), 0x0326: ("uni0326", "below"), 0x0312: ("uni0312", "above"),
             0x0313: ("uni0313", "above"), 0x0315: ("uni0315", "above"), 0x0332: ("uni0332", "below"),
             0x035F: ("uni035F", "below"), 0x0335: ("uni0335", "overlay"), 0x030D: ("uni030D", "above"),
             0x0329: ("uni0329", "below"), 0x032F: ("uni032F", "below"),
             0x1DC4: ("uni1DC4", "above"), 0x1DC5: ("uni1DC5", "above"), 0x1DC6: ("uni1DC6", "above"),
             0x1DC7: ("uni1DC7", "above")}
STACK = {(0x0302, 0x0300): "uni0302_0300", (0x0302, 0x0301): "uni0302_0301", (0x0302, 0x0309): "uni0302_0309",
         (0x0302, 0x0303): "uni0302_0303", (0x0306, 0x0300): "uni0306_0300", (0x0306, 0x0301): "uni0306_0301",
         (0x0306, 0x0309): "uni0306_0309", (0x0306, 0x0303): "uni0306_0303"}
STACK_DX = {0x0301: +0.30, 0x0300: -0.30, 0x0309: +0.22, 0x0303: 0.0}      # x offset of the upper mark, x ink width of lower mark
COMMA_BELOW = {0x136, 0x137, 0x13B, 0x13C, 0x145, 0x146, 0x156, 0x157, 0x122}    # NFD says cedilla; design uses comma
TURNED_COMMA_ABOVE = {0x123}
APOS_CARON = {0x10F: "d", 0x165: "t", 0x13E: "l", 0x13D: "L"}                   # ď ť ľ Ľ : caron drawn as an apostrophe
HORN = {0x1A0: ("O", "Ohorn"), 0x1A1: ("o", "ohorn"), 0x1AF: ("U", "Uhorn"), 0x1B0: ("u", "uhorn")}


def mname(cp):
    return MARKS[cp][0] if cp in MARKS else NEW_MARKS[cp][0]


def mkind(cp):
    return MARKS[cp][2] if cp in MARKS else NEW_MARKS[cp][1]


def add_mark(c, cp, name, contours, kind, center=True):
    """Normalise like the original marks: above -> bottom at y=0; below -> top at y=0; anchors _top/top, _bottom/bottom."""
    f = c.f
    x0, y0, x1, y1 = bbox(contours)
    xc = (x0 + x1) / 2 if center else 0
    if kind == "above": dx, dy = -xc, -y0
    elif kind == "below": dx, dy = -xc, -y1
    elif kind == "horn": dx, dy = 0, 0
    else: dx, dy = -xc, 0
    cs = shift(contours, dx, dy)
    bx0, by0, bx1, by1 = bbox(cs)
    anchors = []
    if kind == "above": anchors = [("_top", 0, 0), ("top", 0, by1 + GAP_MM)]
    elif kind == "below": anchors = [("_bottom", 0, 0), ("bottom", 0, by0 - GAP_MM)]
    elif kind == "horn": anchors = [("_horn", 0, 0)]
    write(f, name, cs, 0, [cp], anchors)
    c.made.append(name)


def horn_shape(c, ay, xm, xo):
    """Horn grown from the *outer* edge of the stroke: its two attachment points sit inside the stroke (xm = middle of the
    stroke at that height) and every other point lies outside it (xo = outer edge), so the counter is never touched.
    It rises to the right and tapers to a tip lighter than the stem."""
    S = c.M.stem
    y0, y1 = ay - 0.55 * S, ay + 0.50 * S
    tx = xo(ay) + 0.62 * S; ty = ay + 1.25 * S; tw = 0.72 * S
    d = [
        ("M", xm(y0), y0),
        ("C", xo(y0) + 0.55 * S, y0, tx, ay - 0.05 * S, tx, ty),
        ("L", tx - tw, ty),
        ("C", tx - tw - 0.02 * S, ty - 0.55 * S, xo(y1) + 0.10 * S, y1 + 0.10 * S, xm(y1), y1),
    ]
    return path(d, c.sign)


def horn_letters(c):
    """Ơ ơ Ư ư : base letter + horn contour, widened to keep the right side-bearing."""
    M = c.M; S = M.stem
    for cp, (src, nm) in HORN.items():
        b = c.bb(src); upper = src.isupper()
        top = M.cap if upper else M.xh
        if src in "oO":
            cy_ = (b[1] + b[3]) / 2; hh_ = (b[3] - b[1]) / 2
            ay = cy_ + 0.74 * (hh_ - 0.5 * S)
        else:
            ay = top - 0.80 * S
        def xo(y, src=src):
            r = runs(c.f, src, y); return r[-1][1]
        def xm(y, src=src):
            r = runs(c.f, src, y)[-1]; return r[1] - 0.5 * min(r[1] - r[0], 1.1 * S)
        cs = c.ol(src) + [horn_shape(c, ay, xm, xo)]
        x1 = bbox(cs)[2]
        width = max(c.w(src), x1 + 40)
        c.put(cp, cs, width, src=src, name=nm)


def double_accents(c):
    """Double grave (030F) and double acute (030B, ˝, and so Ő ő Ű ű) built from two copies of the family's own grave / acute.
    The distance between the copies is measured per master from the ink so that the minimum horizontal clearance between
    the two accents is the same fraction of the stem in every weight and width (a fixed fraction of the accent's box made
    the slanted strokes touch)."""
    S = c.M.stem; gap = 0.60 * S
    def offset(name):
        b = c.bb(name); m = 1e9; y = b[1] + 3
        while y < b[3] - 3:
            r = runs(c.f, name, y)
            if r: m = min(m, r[0][0] - r[-1][1])
            y += 4
        return gap - m
    for cp, nm, src in ((0x30F, "uni030F", "grave"), (0x30B, "hungarumlautcomb", "acute")):
        g = c.ol(src); b = bbox(g); d = offset(src); xc = (b[0] + b[2]) / 2
        add_mark(c, cp, nm, shift(g, -d / 2 - xc, 0) + shift(g, d / 2 - xc, 0), "above")
    g = c.ol("acute"); d = offset("acute")
    cs = shift(g, -d / 2, 0) + shift(g, d / 2, 0); bb = bbox(cs)
    W = round(bb[2] - bb[0] + 2 * 70)
    write(c.f, "hungarumlaut", shift(cs, W / 2 - (bb[0] + bb[2]) / 2, 0), W, [0x2DD])
    c.made.append("hungarumlaut")


def new_marks(c):
    f = c.f; M = c.M; S = M.stem
    # 0309 hook above : the hook of the glottal-stop drawing, scaled to the accent size
    q = c.ol(gname(0x294)); qb = bbox(q); ab = c.bb("acute")
    hk = ab[3] - ab[1]
    sy = 1.05 * hk / (qb[3] - qb[1])
    r_s, r_h = sup_retention(M)
    ym = make_ymap(qb[1], qb[3], qb[1] * sy, qb[3] * sy)
    cs = warp(q, c.sign, ym, sy * 0.95, 0, (0.78 - sy * 0.95) * S / 2, (0.78 - sy) * M.Hh / 2)
    add_mark(c, 0x309, "hookabovecomb", cs, "above")
    # 030F double grave, 0311 inverted breve, 030D / 0329 vertical lines, 032F inverted breve below
    double_accents(c)
    br = c.ol("breve"); bb_ = bbox(br)
    add_mark(c, 0x311, "uni0311", rot180(br, (bb_[0] + bb_[2]) / 2, (bb_[1] + bb_[3]) / 2), "above")
    add_mark(c, 0x32F, "uni032F", rot180(br, (bb_[0] + bb_[2]) / 2, (bb_[1] + bb_[3]) / 2), "below")
    add_mark(c, 0x30D, "uni030D", c.ol("quotesingle"), "above")
    add_mark(c, 0x329, "uni0329", c.ol("quotesingle"), "below")
    # horn (combining): same shape as the drawn horn letters, anchored at its attachment point
    hs = [horn_shape(c, 0, lambda y: 0.0, lambda y: 0.5 * S)]
    add_mark(c, 0x31B, "uni031B", hs, "horn", center=False)
    # comma marks
    add_mark(c, 0x326, "uni0326", c.ol("comma"), "below")
    add_mark(c, 0x312, "uni0312", c.ol("quoteleft"), "above")
    add_mark(c, 0x313, "uni0313", c.ol("quoteright"), "above")
    qr = c.ol("quoteright"); qrb = bbox(qr)
    add_mark(c, 0x315, "uni0315", qr, "above")
    # low line, double macron below, short stroke overlay
    t = 0.85 * M.bar
    add_mark(c, 0x332, "uni0332", [rect(-250, 0, 250, t, c.sign)], "below")
    add_mark(c, 0x35F, "uni035F", [rect(-250, 0, 640, t, c.sign)], "below", center=False)
    add_mark(c, 0x335, "uni0335", [rect(-140, M.xh * 0.5 - t / 2, 140, M.xh * 0.5 + t / 2, c.sign)], "overlay")
    # tone marks stacked: macron-acute etc. (lower mark first, then the upper one on its `top` anchor)
    for cp, nm, lo, up in ((0x1DC4, "uni1DC4", 0x304, 0x301), (0x1DC5, "uni1DC5", 0x300, 0x304),
                           (0x1DC6, "uni1DC6", 0x304, 0x300), (0x1DC7, "uni1DC7", 0x301, 0x304)):
        lg, ug = f[mname(lo)], f[mname(up)]
        ly = lg.getBounds(f)[3]
        la = {a.name: (a.x, a.y) for a in lg.anchors}; ua = {a.name: (a.x, a.y) for a in ug.anchors}
        oy = la["top"][1] - ua["_top"][1]
        cs = outline(f, mname(lo)) + shift(outline(f, mname(up)), 0, oy)
        add_mark(c, cp, nm, cs, "above", center=False)
        f[nm].anchors.clear()
        top_y = bbox(cs)[3]
        f[nm].anchors.append(Anchor(0, 0, name="_top")); f[nm].anchors.append(Anchor(0, top_y + GAP_MM, name="top"))
    # Vietnamese stacked marks
    for (lo, up), nm in STACK.items():
        lg, ug = f[mname(lo)], f[mname(up)]
        lb = lg.getBounds(f); w = lb[2] - lb[0]
        la = {a.name: (a.x, a.y) for a in lg.anchors}; ua = {a.name: (a.x, a.y) for a in ug.anchors}
        ox = STACK_DX[up] * w; oy = la["top"][1] - ua["_top"][1] - (14 if up != 0x303 else 0)
        write(f, nm, [], 0, None, [("_top", 0, 0), ("top", ua["top"][0] + ox, ua["top"][1] + oy)],
              [(mname(lo), (1, 0, 0, 1, 0, 0)), (mname(up), (1, 0, 0, 1, ox, oy))])
        c.made.append(nm)


# ------------------------------------------------------------------------------------------------ anchors
def add_anchors(c, base_names):
    f = c.f; M = c.M
    def b_(n): return f[n].getBounds(f)
    gapU = b_("acute")[1] + (b_("Aacute")[3] - b_("acute")[3]) - b_("A")[3]
    gapL = b_("acute")[1] + (b_("aacute")[3] - b_("acute")[3]) - b_("a")[3]
    for name in base_names:
        g = f[name]
        if not g.contours and not g.components: continue
        ch = chr(g.unicodes[0]) if g.unicodes else None
        upper = bool(ch) and ch.isupper()
        x0, y0, x1, y1 = b_(name)
        gap = gapU if upper else gapL
        xc = (x0 + x1) / 2
        keep = [a for a in g.anchors if a.name not in ("top", "bottom", "ogonek", "horn")]
        g.anchors.clear()
        for a in keep: g.anchors.append(a)
        g.anchors.append(Anchor(round(xc), round(y1 + gap), name="top"))
        g.anchors.append(Anchor(round(xc), round(y0 - GAP_BELOW), name="bottom"))
        g.anchors.append(Anchor(round(x1 - 0.12 * (x1 - x0)), round(min(y0, 0)), name="ogonek"))
        g.anchors.append(Anchor(round(x1 - 0.30 * M.stem), round(y1 - 0.9 * M.stem), name="horn"))


def horn_anchors(c):
    """Horn letters keep the anchors of the plain letter (marks sit over the body, not over the horn)."""
    f = c.f
    for cp, (src, nm) in HORN.items():
        g = f[nm]; g.anchors.clear()
        for a in f[src].anchors:
            if a.name in ("top", "bottom", "ogonek"): g.anchors.append(Anchor(a.x, a.y, name=a.name))
        # the horn sits in the way of an above mark only at the top right: nudge `top` left a little
        for a in g.anchors:
            if a.name == "top": a.x = round(a.x - 0.15 * c.M.stem)


# ------------------------------------------------------------------------------------------------ composites
def decompose_target(cp):
    d = unicodedata.normalize("NFD", chr(cp))
    if len(d) < 2: return None
    return ord(d[0]), [ord(x) for x in d[1:]]


def anchor_drawn_composites(c, glyph_for_cp):
    """Precomposed letters drawn by hand in the original fonts (è é ñ ä …) carry no anchors, so a further combining mark
    typed after them (ẹ + acute, è + macron below …) had nothing to attach to.  Give them the base letter's anchors, with
    top / bottom re-measured from the drawn outline when an accent occupies that side.  Outlines are not touched."""
    f = c.f; n = 0
    for cp, nm in sorted(glyph_for_cp.items()):
        if nm not in f or cp < 0xC0: continue
        g = f[nm]
        if g.anchors or not (g.contours or g.components): continue
        dec = decompose_target(cp)
        if not dec: continue
        base_cp, marks = dec
        if any(m not in MARKS and m not in NEW_MARKS for m in marks): continue
        bn = glyph_for_cp.get(base_cp)
        if not bn or bn not in f or not f[bn].anchors: continue
        used = {{"above": "top", "below": "bottom", "cedilla": "bottom", "ogonek": "ogonek", "horn": "horn"}.get(mkind(m), "") for m in marks}
        bb = g.getControlBounds(f)
        if not bb: continue
        ba = {a.name: (a.x, a.y) for a in f[bn].anchors}
        out = []
        for name, (x, y) in ba.items():
            if name == "top" and "top" in used: y = bb[3] + GAP_MM
            elif name == "bottom" and "bottom" in used: y = bb[1] - GAP_MM
            elif name in used: continue
            out.append(Anchor(round(x), round(y), name=name))
        for a in out: g.anchors.append(a)
        n += 1
    return n


def optical_j(c, glyph_for_cp):
    """J and dotless j carry a hook on the left, so the bounding-box centre sits well left of the stem.  Accents over
    Ĵ ĵ ǰ are centred on the stem (nudged 0.15 stem-widths toward the hook, where the weight of the letter is)."""
    f = c.f; S = c.M.stem; n = 0
    def stem_cx(name, y):
        r = runs(f, name, y)
        return (r[-1][0] + r[-1][1]) / 2 if r else None
    for base, y in (("J", 0.5 * c.M.cap), (glyph_for_cp.get(0x237), 250)):
        if not base or base not in f: continue
        xc = stem_cx(base, y)
        if xc is None: continue
        tx = round(xc - 0.15 * S)
        for a in f[base].anchors:
            if a.name == "top": a.x = tx
        for cp in (0x134, 0x135, 0x1F0):
            nm = glyph_for_cp.get(cp)
            if not nm or nm not in f: continue
            g = f[nm]
            if not g.components or g.components[0].baseGlyph != base: continue
            mk = g.components[1]; mg = f[mk.baseGlyph]
            ma = {a.name: a.x for a in mg.anchors}
            ox = tx - ma.get("_top", 0)
            t = mk.transformation
            mk.transformation = (t[0], t[1], t[2], t[3], ox, t[5])
            for a in g.anchors:
                if a.name == "top": a.x = tx
            n += 1
    return n


def unify_cedillas(c):
    """One cedilla for the whole family.  The combining mark (uni0327) and the spacing cedilla (¸) are the same drawing; it is given
    the weight of this master (stroke 57.5 + 0.25 x (stem - 100): 57 in the Regular masters, 70 in the Bold ones, which is what the
    designer's own Ç did), keeping its hook bottom at -228.  Idempotent: only the difference to the target is applied."""
    f = c.f; S = c.M.stem
    target = 57.5 + 0.25 * (S - 100.0)
    r = runs(f, "cedilla", -40)
    if not r: return
    cur = r[0][1] - r[0][0]; d = (target - cur) / 2
    if abs(d) < 0.5: return
    for nm in ("cedilla", "uni0327"):
        g = f[nm]; ol = outline(f, nm); b0 = bbox(ol)
        ol = warp(ol, c.sign, None, 1.0, 0.0, d, d)
        b1 = bbox(ol); ol = shift(ol, 0, b0[1] - b1[1])               # keep the hook bottom where it was
        write(f, nm, ol, g.width, list(g.unicodes), [(a.name, a.x, a.y) for a in g.anchors], gen=False)


def cedilla_c(c, cm):
    """Ç and ç as C / c + the common cedilla (the drawn ones had a smaller, differently weighted hook)."""
    for cp in (0xC7, 0xE7):
        build_composite(c, cp, cm, lambda q: {0xC7: "Ccedilla", 0xE7: "ccedilla"}[q])


def build_composite(c, cp, glyph_for_cp, nm_for):
    """Return True when a composite for `cp` was built."""
    f = c.f
    dec = decompose_target(cp)
    if not dec: return False
    base_cp, marks = dec
    # design choices that differ from the canonical decomposition
    if cp in COMMA_BELOW: marks = [0x326 if m == 0x327 else m for m in marks]
    if cp in TURNED_COMMA_ABOVE: marks = [0x312 if m == 0x327 else m for m in marks]
    for m in marks:
        if m not in MARKS and m not in NEW_MARKS: return False
    # horn letters
    horn = False
    if 0x31B in marks:
        key = [k for k, (s, n) in HORN.items() if ord(s) == base_cp]
        if not key: return False
        bname = HORN[key[0]][1]; marks = [m for m in marks if m != 0x31B]; horn = True
    else:
        has_above = any(mkind(m) == "above" for m in marks)
        if base_cp == 0x69 and has_above: bname = "dotlessi"
        elif base_cp == 0x6A and has_above: bname = gname(0x237)
        else: bname = glyph_for_cp.get(base_cp)
    if not bname or bname not in f: return False
    base = f[bname]
    att = {a.name: (a.x, a.y) for a in base.anchors}
    comps = [(bname, (1, 0, 0, 1, 0, 0))]
    # apostrophe-like caron (ď ť ľ Ľ)
    if cp in APOS_CARON:
        bb_ = base.getBounds(f); q = f["quoteright"]; qb = q.getBounds(f)
        if cp == 0x13D:
            r = runs(f, "L", 400); xr = r[0][1]; top = c.M.cap
        elif cp == 0x10F:
            r = runs(f, "d", 650); xr = r[-1][1]; top = bb_[3]
        elif cp == 0x13E:
            r = runs(f, "l", 650); xr = r[0][1]; top = bb_[3]
        else:
            xr = bb_[2]; top = bb_[3]
        dx = xr + 22 - qb[0]; dy = top - qb[3]
        g = write(f, nm_for(cp), [], 0, [cp], list(base.anchors and []), [(bname, (1, 0, 0, 1, 0, 0)), ("quoteright", (1, 0, 0, 1, dx, dy))])
        g.width = round(max(base.width, qb[2] + dx + 30))
        for a in base.anchors:
            if a.name != "top": g.anchors.append(Anchor(a.x, a.y, name=a.name))
        c.made.append(nm_for(cp)); return True
    # sequence of marks, stacking above-marks that have a dedicated stacked glyph
    seq = []; i = 0
    while i < len(marks):
        if i + 1 < len(marks) and (marks[i], marks[i + 1]) in STACK:
            seq.append(STACK[(marks[i], marks[i + 1])]); i += 2
        else:
            seq.append(marks[i]); i += 1
    for m in seq:
        if isinstance(m, str):
            mg = f[m]; kind = "above"
        else:
            mg = f[mname(m)]; kind = mkind(m)
        fam = {"above": "top", "below": "bottom", "cedilla": "bottom", "ogonek": "ogonek", "horn": "horn", "overlay": None}[kind]
        if fam is None: continue
        if fam not in att: return False
        ma = {a.name: (a.x, a.y) for a in mg.anchors}
        if "_" + fam not in ma: return False
        ox, oy = att[fam][0] - ma["_" + fam][0], att[fam][1] - ma["_" + fam][1]
        if kind == "cedilla": oy = -228.0 - mg.getBounds(f)[1]      # every cedilla hangs to the same depth, whatever the letter's overshoot
        comps.append((mg.name, (1, 0, 0, 1, ox, oy)))
        if fam in ma: att[fam] = (ma[fam][0] + ox, ma[fam][1] + oy)
    g = write(f, nm_for(cp), [], base.width, [cp], None, comps)
    used = set()
    for m in marks:
        k = mkind(m); used.add({"above": "top", "below": "bottom", "cedilla": "bottom", "ogonek": "ogonek", "horn": "horn"}.get(k, ""))
    for a in base.anchors:
        if a.name == "top" and "top" in used: continue
        if a.name == "bottom" and "bottom" in used: continue
        if a.name == "ogonek" and "ogonek" in used: continue
        g.anchors.append(Anchor(a.x, a.y, name=a.name))
    # anchors of the topmost mark remain available for further stacking
    for fam in ("top", "bottom"):
        if fam in used and fam in att:
            g.anchors.append(Anchor(round(att[fam][0]), round(att[fam][1]), name=fam))
    join_groups(f, g.name, bname)
    c.made.append(g.name)
    return True
