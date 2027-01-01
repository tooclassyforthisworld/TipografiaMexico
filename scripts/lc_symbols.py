#!/usr/bin/env python3
"""Arrows (from the family's own arrow1-6), superior / inferior digits, fractions, modifier letters, currency signs,
geometric shapes and assorted symbols for the extended Latin coverage."""
import math
from lc_engine import *
from lc_letters import Ctx, gname, finish, stem_at, hbar, diag, move_nodes, MINSB

SY = 316.0 / 532.0           # reduction of the volaes (superior letters)
SX = 0.70
DIGITS = "zero one two three four five six seven eight nine".split()
SUP_CP = {0: 0x2070, 1: 0xB9, 2: 0xB2, 3: 0xB3, 4: 0x2074, 5: 0x2075, 6: 0x2076, 7: 0x2077, 8: 0x2078, 9: 0x2079}
SUB_CP = {i: 0x2080 + i for i in range(10)}


def sup_names():
    return {i: gname(cp) for i, cp in SUP_CP.items()}


def reduce_glyph(c, contours, src_top, kind):
    """Reduced form of a digit/letter outline: top of the flat height src_top at the superior/inferior position."""
    M = c.M
    r_s, r_h = sup_retention(M)
    new_h = SY * src_top
    if kind == "sup": base = M.cap - new_h
    elif kind == "sub": base = -0.16 * M.cap
    else: base = 0.0                                  # dnom
    return restyle(contours, c.sign, M, new_h, src_top, SX, r_stem=r_s, r_hair=r_h, dst_base=base)


def digits_small(c):
    M = c.M
    f = c.f
    for i, nm in enumerate(DIGITS):
        src = c.ol(nm); w = c.w(nm)
        for kind, cp_map, suffix in (("sup", SUP_CP, None), ("sub", SUB_CP, None), ("dnom", None, ".dnom")):
            cs = reduce_glyph(c, src, 717.0, kind)
            x0, _, x1, _ = bbox(cs)
            lsb = lsb_rsb(f, nm); sb = max(30.0, lsb[0] * SX)
            cs = shift(cs, sb - x0, 0)
            width = round((x1 - x0) + 2 * sb)
            if cp_map is not None:
                c.put(cp_map[i], cs, width, src=nm)
            else:
                write(f, nm + ".dnom", cs, width, None); c.made.append(nm + ".dnom")


FRAC = {0xBC: (1, 4), 0xBD: (1, 2), 0xBE: (3, 4), 0x2153: (1, 3), 0x2154: (2, 3)}


def fractions(c):
    f = c.f
    for cp, (n, d) in FRAC.items():
        nn = gname(SUP_CP[n]); dd = DIGITS[d] + ".dnom"
        wn = f[nn].width; wf = f["fraction"].width
        comps = [(nn, (1, 0, 0, 1, 0, 0)), ("fraction", (1, 0, 0, 1, wn, 0)), (dd, (1, 0, 0, 1, wn + wf, 0))]
        write(f, gname(cp), [], wn + wf + f[dd].width, [cp], None, comps); c.made.append(gname(cp))


def small_letters(c):
    """Modifier letters: superior forms built exactly like the volaes (same reduction and retention)."""
    M = c.M; f = c.f
    items = [(0x2B7, "w", 532), (0x2B8, "y", 532), (0x1DBB, "z", 532), (0x2071, "dotlessi", 532), (0x207F, "n", 532),
             (0x1D4B, gname(0x25B), 532), (0x1D53, gname(0x254), 532),
             (0x1DB7, gname(0x28A), 532),
             (0x2C0, gname(0x294), 718), (0x2C1, gname(0x295), 718), (0x2E4, gname(0x295), 718)]
    r_s, r_h = sup_retention(M)
    for cp, src, top in items:
        cs = c.ol(src)
        b = bbox(cs)
        if top == 718:
            sy = 0.52 if cp == 0x2E4 else 0.58
            new_h = sy * (b[3] - b[1])
            ymap = make_ymap(b[1], b[3], M.cap - new_h, M.cap)
            cs = warp(cs, c.sign, ymap, SX, 0, (r_s - SX) * M.S / 2, (r_h - ymap.k) * M.Hh / 2)
        else:
            cs = restyle(cs, c.sign, M, SY * top, top, SX, r_stem=r_s, r_hair=r_h, dst_base=M.cap - SY * top)
        x0, _, x1, _ = bbox(cs)
        sb = 30.0
        cs = shift(cs, sb - x0, 0)
        c.put(cp, cs, round(x1 - x0 + 2 * sb), src=None)
    # ⁱ keeps the dot of i: use i itself
    cs = c.ol("i"); b = bbox(cs)
    cs = restyle(cs, c.sign, M, SY * 532, 532, SX, r_stem=r_s, r_hair=r_h, dst_base=M.cap - SY * 532)
    # i has a dot above the x-height: rebuild from the ink bounds instead of the flat-height map
    ym = make_ymap(0, b[3], M.cap - SY * b[3], M.cap)
    cs = warp(c.ol("i"), c.sign, ym, SX, 0, (r_s - SX) * M.S / 2, (r_h - ym.k) * M.Hh / 2)
    x0, _, x1, _ = bbox(cs)
    c.put(0x2071, shift(cs, 30 - x0, 0), round(x1 - x0 + 60))
    # ᶤ  small i with stroke: the family's ɨ (dot + bar) reduced exactly like ⁱ, so the stroke stays straight
    src = "istroke"; b = bbox(c.ol(src))
    ym = make_ymap(0, b[3], M.cap - SY * b[3], M.cap)
    cs = warp(c.ol(src), c.sign, ym, SX, 0, (r_s - SX) * M.S / 2, (r_h - ym.k) * M.Hh / 2)
    x0, _, x1, _ = bbox(cs)
    c.put(0x1DA4, shift(cs, 30 - x0, 0), round(x1 - x0 + 60))


# ------------------------------------------------------------------------------------------------- arrows
ARROW_SRC = {0x2190: ("arrow5", 0), 0x2191: ("arrow1", 0), 0x2192: ("arrow4", 0), 0x2193: ("arrow1", 180),
             0x2196: ("arrow2", 0), 0x2197: ("arrow3", 0), 0x2198: ("arrow2", 180), 0x2199: ("arrow3", 180)}


def arrows(c, scale=0.70, scale2=0.60):
    """Unicode arrows from the family's own pre-existing arrow1-5 drawings (down arrow = arrow1 turned 180 degrees, since arrow6 is a differently proportioned drawing) (road-sign arrows), re-proportioned to sit
    with text: uniform scale, shaft weight set to the master's stem, centred on the text axis."""
    M = c.M; f = c.f
    t0 = float(vruns(f, "arrow4", 300)[0][1] - vruns(f, "arrow4", 300)[0][0])       # shaft thickness of the drawing
    yc = 0.45 * M.cap
    sb = 70.0
    def prep(src, rot, s):
        cs = c.ol(src)
        if rot == 180:
            b = bbox(cs); cs = rot180(cs, (b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
        d = (M.stem * 0.92 - s * t0) / 2
        cs = warp(cs, c.sign, lambda y, s=s: y * s, s, 0, d, d)
        return cs
    def place(cs, w_extra=0):
        b = bbox(cs)
        cs = shift(cs, sb - b[0], yc - (b[1] + b[3]) / 2)
        b = bbox(cs)
        return cs, round(b[2] + sb)
    for cp, (src, rot) in ARROW_SRC.items():
        cs, w = place(prep(src, rot, scale))
        c.put(cp, cs, w, src=None)
    # double arrows: two heads joined by a common shaft (union of the two single arrows, overlapping shafts)
    for cp, (a, b_, horiz) in ((0x2194, ("arrow5", "arrow4", True)), (0x2195, ("arrow1", "arrow1", False))):
        A = prep(a, 0, scale2); B = prep(b_, 0 if horiz else 180, scale2)
        ba, bb_ = bbox(A), bbox(B)
        L = (ba[2] - ba[0]) if horiz else (ba[3] - ba[1])
        e = 0.62 * L
        if horiz:
            B = shift(B, (ba[0] - bb_[0]) + e, (ba[1] + ba[3]) / 2 - (bb_[1] + bb_[3]) / 2)
        else:
            B = shift(B, (ba[0] + ba[2]) / 2 - (bb_[0] + bb_[2]) / 2, (ba[1] - e) - bb_[1])
        cs, w = place(A + B)
        c.put(cp, cs, w, src=None)


# ------------------------------------------------------------------------------------------------- geometric shapes
def tri_pts(cx, cy, R, ang):
    return [(cx + R * math.cos(math.radians(ang + 120 * k)), cy + R * math.sin(math.radians(ang + 120 * k))) for k in range(3)]


def inset(pts, t):
    """Inset a convex polygon by t (towards its centroid, keeping parallel edges)."""
    n = len(pts); cx = sum(p[0] for p in pts) / n; cy = sum(p[1] for p in pts) / n
    # inradius of the polygon
    def dist(i):
        a, b = pts[i], pts[(i + 1) % n]; dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy)
        return abs(dx * (a[1] - cy) - dy * (a[0] - cx)) / L
    r = min(dist(i) for i in range(n)); k = (r - t) / r
    return [(cx + (x - cx) * k, cy + (y - cy) * k) for x, y in pts]


def shapes(c):
    M = c.M; sg = c.sign; S = M.stem
    yc = 0.40 * M.cap
    tk = 0.70 * S                                              # outline thickness of hollow shapes
    sb = 60.0
    def put(cp, cs, name=None):
        b = bbox(cs); cs = shift(cs, sb - b[0], 0)
        c.put(cp, cs, round(b[2] - b[0] + 2 * sb), name=name)
    def ring(outer, inner): return [orient(outer, sg), orient(inner, -sg)]
    for big, size in ((True, 0.70 * M.cap), (False, 0.36 * M.cap)):
        h = size / 2
        sq = lambda: rect(-h, yc - h, h, yc + h, sg)
        t = tk if big else 0.55 * tk
        sqi = lambda: rect(-h + t, yc - h + t, h - t, yc + h - t, sg)
        if big:
            put(0x25A0, [sq()]); put(0x25A1, ring(sq(), sqi()))
            put(0x25CF, [ellipse(0, yc, h * 1.05, h * 1.05, sg)])
            put(0x25CB, ring(ellipse(0, yc, h * 1.05, h * 1.05, sg), ellipse(0, yc, h * 1.05 - t, h * 1.05 - t, sg)))
            put(0x25C6, [poly([(0, yc + h * 1.25), (h * 1.25, yc), (0, yc - h * 1.25), (-h * 1.25, yc)], sg)])
            dm = [(0, yc + h * 1.25), (h * 1.25, yc), (0, yc - h * 1.25), (-h * 1.25, yc)]
            put(0x25C7, ring(poly(dm, sg), poly(inset(dm, t), sg)))
        else:
            put(0x25AA, [sq()]); put(0x25AB, ring(sq(), sqi()))
            put(0x25E6, ring(ellipse(0, yc, h * 1.05, h * 1.05, sg), ellipse(0, yc, h * 1.05 - t, h * 1.05 - t, sg)))
        R = h * 1.30
        for ang, filled, hollow in ((90, 0x25B2 if big else 0x25B4, 0x25B3 if big else 0x25B5),
                                    (-90, 0x25BC if big else 0x25BE, 0x25BD if big else 0x25BF),
                                    (0, 0x25B6 if big else 0x25B8, 0x25B7 if big else 0x25B9),
                                    (180, 0x25C0 if big else 0x25C2, 0x25C1 if big else 0x25C3)):
            pts = tri_pts(0, yc, R, ang)
            put(filled, [poly(pts, sg)]); put(hollow, ring(poly(pts, sg), poly(inset(pts, t), sg)))


# ------------------------------------------------------------------------------------------------- misc symbols
def chevrons(c):
    """⟨ ⟩ : two tapered arms meeting at an apex, modulated like the family's parentheses -- thin at the ends, fat at the middle.
    End thickness and height are the parenthesis' own (end-cut length, extremes); apex thickness is 0.9 of the parenthesis' thickness
    at mid-height.  One six-node contour in every master."""
    f = c.f; sg = c.sign
    pb = c.bb("parenleft"); top, bot = pb[3], pb[1]; mid = (top + bot) / 2
    r = runs(f, "parenleft", mid); tm = 0.90 * (r[0][1] - r[0][0])
    pts = sorted([(p.x, p.y) for ct in f["parenleft"].contours for p in ct.points], key=lambda q: -q[1])[:2]
    te = math.dist(*pts)
    dxs = 0.80 * (pb[2] - pb[0])                                   # horizontal run of the centre line
    # upper arm A (top end) -> B (apex); normals: n_in points to the inside (+x side) of the chevron
    def arm(ay):
        vx, vy = -dxs, mid - ay; L = math.hypot(vx, vy); vx, vy = vx / L, vy / L
        nin = (-vy, vx)
        return vx, vy, nin
    ay = top - te / 2 * abs(arm(top)[2][1]) - 0.0                  # so the end cut's upper corner touches the top
    for _ in range(4):
        vx, vy, nin = arm(ay); ay = top - te / 2 * abs(nin[1])
    vx, vy, nin = arm(ay)
    A = (dxs, ay); B = (0.0, mid)
    def edge(side, tt_a, tt_b):                                    # side = +1 inner, -1 outer
        return ((A[0] + side * nin[0] * tt_a / 2, A[1] + side * nin[1] * tt_a / 2),
                (B[0] + side * nin[0] * tt_b / 2, B[1] + side * nin[1] * tt_b / 2))
    def at_mid(e):                                                 # x where edge crosses y = mid
        (x0, y0), (x1, y1) = e; t = (mid - y0) / (y1 - y0); return x0 + t * (x1 - x0)
    eo, ei = edge(-1, te, tm), edge(+1, te, tm)
    xo, xi = at_mid(eo), at_mid(ei)
    mir = lambda p: (p[0], 2 * mid - p[1])
    P = [eo[0], (xo, mid), mir(eo[0]), mir(ei[0]), (xi, mid), ei[0]]
    x0 = min(p[0] for p in P); x1 = max(p[0] for p in P)
    lsb = pb[0]; W = round(x1 - x0 + 2 * lsb)
    left = [(p[0] - x0 + lsb, p[1]) for p in P]
    right = [(W - q[0], q[1]) for q in left]
    c.put(0x27E8, [poly(left, sg)], W); c.put(0x27E9, [poly(right, sg)], W)


def currency(c):
    M = c.M; S = M.stem; cap, xh = M.cap, M.xh
    T = M.bar
    # ₲ guarani, ฿ baht, ₿ bitcoin: the dollar sign's own device -- a trapezoidal stub at the top and one at the bottom
    # (never a line through the letter).  Stub height / width / flare are measured on this master's `dollar`.
    db = c.bb("dollar"); dtop, dbot = db[3], db[1]
    wr = runs(c.f, "dollar", dtop - 3); w_out = float(wr[0][1] - wr[0][0])
    sw = 0.78                                                                # inner / outer width, as the dollar's stubs

    def stubs(name, cps, xs_top, xs_bot, k=1.0):
        """xs_*: stub centres; k scales the stub width.  Stubs sink 24 units into the letter so they never split."""
        cs = list(c.ol(name)); bb = bbox(cs)
        for xc_ in xs_top:
            yi = max(r[1] for r in vruns(c.f, name, xc_)) - 24
            w = w_out * k
            cs.append(poly([(xc_ - w * sw / 2, yi), (xc_ + w * sw / 2, yi), (xc_ + w / 2, dtop), (xc_ - w / 2, dtop)], c.sign))
        for xc_ in xs_bot:
            yi = min(r[0] for r in vruns(c.f, name, xc_)) + 24
            w = w_out * k
            cs.append(poly([(xc_ - w / 2, dbot), (xc_ + w / 2, dbot), (xc_ + w * sw / 2, yi), (xc_ - w * sw / 2, yi)], c.sign))
        for cp in cps: finish(c, cp, cs, name)

    def flat(name, top):
        """x-interval along which the outline's top (or bottom) edge is flat."""
        b_ = c.bb(name); ext = b_[3] if top else b_[1]; xs = []
        x = b_[0] + 2
        while x < b_[2] - 2:
            r = vruns(c.f, name, x)
            if r and abs((max(q[1] for q in r) if top else min(q[0] for q in r)) - ext) < 6: xs.append(x)
            x += 3
        return (min(xs), max(xs)) if xs else (b_[0], b_[2])
    # ₲ : G, stubs at the apex of its round top and bottom
    def apex(name, top):
        b_ = c.bb(name); ext = b_[3] if top else b_[1]; xs = []
        x = b_[0] + 2
        while x < b_[2] - 2:
            r = vruns(c.f, name, x)
            if r and abs((max(q[1] for q in r) if top else min(q[0] for q in r)) - ext) < 5: xs.append(x)
            x += 3
        return (min(xs) + max(xs)) / 2 if xs else (b_[0] + b_[2]) / 2
    xg = (apex("G", True) + apex("G", False)) / 2
    stubs("G", [0x20B2], [xg], [xg])
    ft, fb = flat("B", True), flat("B", False)
    xt = (ft[0] + ft[1]) / 2; xb_ = (fb[0] + fb[1]) / 2; xm = (xt + xb_) / 2
    stubs("B", [0xE3F], [xm], [xm])                                          # ฿  one stub top and bottom
    L = min(ft[1] - ft[0], fb[1] - fb[0]); x0_ = max(ft[0], fb[0])
    xs2 = [x0_ + 0.27 * L, x0_ + 0.73 * L]
    stubs("B", [0x20BF], xs2, xs2, k=0.62)                                   # ₿  two narrower stubs
    # ₦ ₩ ₭ ₱ ₴ ₽ ₮ ₸ ₵ ₡ ₺ ₫ ₨
    def two_bars(cp, src, y1, y2, ext=0.35):
        b = c.bb(src); w = b[2] - b[0]
        finish(c, cp, c.ol(src) + [hbar(c, b[0] - ext * S * 0.0 - 0.15 * w, b[2] + 0.15 * w, y, M.bar * 0.9) for y in (y1, y2)], src)
    two_bars(0x20A6, "N", 0.40 * cap, 0.60 * cap)
    two_bars(0x20A9, "W", 0.36 * cap, 0.56 * cap)
    two_bars(0x20B4, "S", 0.42 * cap, 0.58 * cap)
    two_bars(0x20B1, "P", 0.45 * cap, 0.60 * cap)
    b = c.bb("K"); finish(c, 0x20AD, c.ol("K") + [hbar(c, b[0] - 0.12 * (b[2] - b[0]), b[2] + 0.02 * (b[2] - b[0]), 0.46 * cap)], "K")
    a, bb_ = stem_at(c, "P", 40, "first")
    finish(c, 0x20BD, c.ol("P") + [hbar(c, a - 0.9 * S, bb_ + 1.5 * S, 0.30 * cap)], "P")
    a, bb_ = stem_at(c, "T", 300, "widest")
    finish(c, 0x20AE, c.ol("T") + [hbar(c, a - 0.9 * S, bb_ + 0.9 * S, 0.44 * cap)], "T")
    b = c.bb("T"); finish(c, 0x20B8, c.ol("T") + [hbar(c, b[0], b[2], cap - 2.1 * M.bar)], "T")
    b = c.bb("C"); xcc = (b[0] + b[2]) / 2
    finish(c, 0x20B5, c.ol("C") + [rect(xcc - 0.3 * S, -70, xcc + 0.3 * S, cap + 70, c.sign)], "C")
    tp = 0.55 * S
    finish(c, 0x20A1, c.ol("C") + [diag(c, (b[0] + 0.20 * (b[2] - b[0]), -0.08 * cap), (b[0] + 0.62 * (b[2] - b[0]), 1.08 * cap), tp),
                                  diag(c, (b[0] + 0.42 * (b[2] - b[0]), -0.08 * cap), (b[0] + 0.84 * (b[2] - b[0]), 1.08 * cap), tp)], "C")
    b = c.bb("L"); w = b[2] - b[0]
    finish(c, 0x20BA, c.ol("L") + [diag(c, (b[0] - 0.02 * w, 0.32 * cap), (b[0] + 0.78 * w, 0.62 * cap), tp * 1.15)], "L")
    # ₫ : đ with an underline
    dc = gname(0x111); b = c.bb(dc)
    finish(c, 0x20AB, c.ol(dc) + [hbar(c, b[0], b[2], -0.14 * cap, M.bar * 0.9)], dc)
    # ₨ : R followed by a small s
    R_ = c.f["R"]; sname = gname(0x2E2)
    write(c.f, gname(0x20A8), [], R_.width + c.f[sname].width - 20, [0x20A8], None,
          [("R", (1, 0, 0, 1, 0, 0)), (sname, (1, 0, 0, 1, R_.width - 20, 0))]); c.made.append(gname(0x20A8))


def misc(c):
    M = c.M; S = M.stem
    # ‖ double vertical line, ′ ″ primes, ∅ empty set
    bar_ = c.ol("bar"); bw = c.w("bar"); gap = 1.35 * S
    c.put(0x2016, bar_ + shift(bar_, gap, 0), bw + gap, src="bar")
    qs = c.ol("quotesingle"); sh = affine(qs, 1, 0, 0.18, 1, 0, 0)
    qb, sb_ = bbox(qs), bbox(sh)
    sh = shift(sh, ((qb[0] + qb[2]) - (sb_[0] + sb_[2])) / 2, 0)
    c.put(0x2032, sh, c.w("quotesingle"), src="quotesingle")
    g = 1.05 * (qb[2] - qb[0]) + 30
    c.put(0x2033, sh + shift(sh, g, 0), c.w("quotesingle") + g, src="quotesingle")
    c.put(0x2205, c.ol("Oslash"), c.w("Oslash"), src="Oslash")
    # circled letters Ⓐ Ⓓ ⓐ
    sg = c.sign
    for cp, src in ((0x24B6, "A"), (0x24B9, "D"), (0x24D0, "a")):
        r = 0.62 * M.cap; cy = 0.5 * M.cap; t = 0.62 * S
        outer = ellipse(0, cy, r, r, sg); inner = ellipse(0, cy, r - t, r - t, sg)
        cs = c.ol(src); b = bbox(cs)
        sx = 0.56; sy = 0.56
        ym = make_ymap(0, b[3] if src == "a" else M.cap, 0, sy * (b[3] if src == "a" else M.cap))
        r_s, r_h = sup_retention(M)
        cs = warp(cs, sg, ym, sx, 0, (r_s - sx) * S / 2 * 0.0 + (0.92 - sx) * S / 2, (0.92 - ym.k) * M.Hh / 2)
        b = bbox(cs)
        cs = shift(cs, -(b[0] + b[2]) / 2, cy - (b[1] + b[3]) / 2)
        allc = [orient(outer, sg), orient(inner, -sg)] + cs
        c.put(cp, shift(allc, r + 60, 0), round(2 * r + 120))
