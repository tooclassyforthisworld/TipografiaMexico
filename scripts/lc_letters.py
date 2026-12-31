#!/usr/bin/env python3
"""Drawn Latin letters (recipes).  Every function takes a Ctx (one master) and writes glyphs; all masters run the
same recipe, so node structure is identical.  See lc_engine.py for the primitives."""
import math, unicodedata
from fontTools.agl import UV2AGL
from lc_engine import *


def gname(cp):
    return UV2AGL.get(cp) or f"uni{cp:04X}"


class Ctx:
    def __init__(self, font):
        self.f = font; self.M = Metrics(font); self.sign = self.M.sign
        self.made = []

    def ol(self, n): return outline(self.f, n)
    def w(self, n): return self.f[n].width
    def bb(self, n): return bbox(self.ol(n))
    def put(self, cp, contours, width, src=None, swap=False, name=None, anchors=None, components=None):
        nm = name or gname(cp)
        write(self.f, nm, contours, width, [cp] if cp else None, anchors, components)
        if src: join_groups(self.f, nm, src, swap)
        self.made.append(nm)
        return nm

    # ---- derived sizes
    def cap_from_lc(self, contours, src_h=None, sx=1.0, r=1.0):
        """Lowercase form re-proportioned to cap height with its stems kept."""
        M = self.M
        return restyle(contours, self.sign, M, M.cap, M.xh, sx, r_stem=r, r_hair=r)


# ====================================================================== turned and reversed letters
def turned(c, cp, src, cy, name=None, caps=False):
    cs = c.ol(src); w = c.w(src)
    c.put(cp, rot180(cs, w / 2, cy), w, src=src, swap=True, name=name)


def reversed_(c, cp, src, name=None):
    cs = c.ol(src); w = c.w(src)
    c.put(cp, mirror_x(cs, w / 2), w, src=src, swap=True, name=name)


def batch_turned(c):
    M = c.M; xh2 = M.xh / 2; cap2 = M.cap / 2
    turned(c, 0x259, "e", xh2)              # ə schwa
    c.put(0x1DD, c.ol(gname(0x259)), c.w(gname(0x259)), src=gname(0x259))                 # ǝ turned e (same drawing)
    turned(c, 0x250, "a", xh2)              # ɐ
    turned(c, 0x28C, "v", xh2)              # ʌ
    turned(c, 0x26F, "m", xh2)              # ɯ
    turned(c, 0x265, "h", xh2)              # ɥ
    turned(c, 0x19C, "M", cap2)             # Ɯ
    turned(c, 0x245, "V", cap2)             # Ʌ
    turned(c, 0x2C6F, "A", cap2)            # Ɐ
    turned(c, 0xA78D, "H", cap2)            # Ɥ
    turned(c, 0x2144, "Y", cap2)            # ⅄
    reversed_(c, 0x254, "c")                # ɔ
    reversed_(c, 0x186, "C")                # Ɔ
    reversed_(c, 0x18E, "E")                # Ǝ
    reversed_(c, 0x190, "three", name="uni0190")     # Ɛ  (reversed three)
    # Ə: capital schwa = schwa re-proportioned to cap height, stems kept
    sc = turned_outline(c, "e", xh2)
    cs = c.cap_from_lc(sc, sx=1.0)
    x0, _, x1, _ = bbox(cs)
    lsb, rsb = lsb_rsb(c.f, gname(0x259))
    cs, wd = fit_width(cs, lsb * 1.1, rsb * 1.1)
    c.put(0x18F, cs, wd, src=gname(0x259))
    # ɛ: small epsilon = reversed three at x-height
    r3 = mirror_x(c.ol("three"), c.w("three") / 2)
    r, rh = sup_retention(M)
    ym = make_ymap(0, 717, 0, M.xh)
    sx = 0.9
    cs = warp(r3, c.sign, ym, sx, 0, (1 - sx) * M.S / 2, (1 - ym.k) * M.Hh / 2)
    cs, wd = fit_width(cs, lsb_rsb(c.f, "c")[1], lsb_rsb(c.f, "c")[0])
    c.put(0x25B, cs, wd, src="c", swap=True)


def turned_outline(c, src, cy):
    return rot180(c.ol(src), c.w(src) / 2, cy)


# ====================================================================== structural elements
MINSB = 40.0


def move_nodes(contours, pred, dx=0.0, dy=0.0):
    return [[(x + dx, y + dy, t, s) if pred(x, y) else (x, y, t, s) for x, y, t, s in cn] for cn in contours]


def finish(c, cp, contours, src, name=None, keep=(), swap=False):
    """Write `contours` with side-bearings of `src` preserved, widening where an added element overhangs."""
    x0, _, x1, _ = bbox(contours)
    w0 = c.w(src); b = c.bb(src)
    lsb0, rsb0 = b[0], w0 - b[2]
    sh = max(0.0, max(MINSB, min(lsb0, MINSB)) - x0) if x0 < MINSB else 0.0
    if sh: contours = shift(contours, sh, 0)
    width = max(w0 + sh, x1 + sh + max(MINSB, min(rsb0, MINSB)))
    nm = c.put(cp, contours, width, src=src, name=name)
    return nm


def stem_at(c, name, y, which):
    """x-extent (a, b) of the first / last / widest ink run of `name` at height y."""
    r = runs(c.f, name, y)
    if which == "first": return r[0]
    if which == "last": return r[-1]
    return max(r, key=lambda t: t[1] - t[0])


def hbar(c, xa, xb, yc, t=None):
    t = t or c.M.bar
    return rect(xa, yc - t / 2, xb, yc + t / 2, c.sign)


def barred(c, cp, src, y, which, ext_l, ext_r, yref=None, name=None, t=None, bar_x=None):
    """src + a horizontal bar crossing its stem found at height `yref` (first / last / widest run)."""
    M = c.M; S = M.stem
    a, b = stem_at(c, src, yref if yref is not None else y, which)
    cs = c.ol(src) + [hbar(c, a - ext_l * S, b + ext_r * S, y, t)]
    return finish(c, cp, cs, src, name)


def hook_tail(c, xl, xr, ys, yb, curl="left", Ro_k=1.35, Lh_k=0.85, y_cap=None):
    """Stem extension from ys down to yb which curls to the left (or right) -- the tail of eng, retroflex hooks..."""
    M = c.M; sw = xr - xl
    th = 0.92 * M.Hh; Ro = Ro_k * sw; Rix = Ro - sw; Riy = Ro - th
    Lh = Lh_k * sw
    cmds = [("M", xr, ys), ("L", xr, yb + Ro), qarc((xr, yb + Ro), (xr - Ro, yb), (xr - Ro, yb + Ro)),
            ("L", xl - Lh, yb), ("L", xl - Lh, yb + th), ("L", xl + Rix, yb + th),
            qarc((xl + Rix, yb + th), (xl, yb + th + Riy), (xl + Rix, yb + th + Riy)), ("L", xl, ys)]
    cn = path(cmds, c.sign)
    if curl == "right": cn = mirror_x([cn], (xl + xr) / 2)[0]
    return cn


def hook_flag(c, xl, xr, ytop, curl="right", drop_k=0.5, Lh_k=0.95, Rk=0.85, tv_k=0.6, stem=True):
    """Flag at the top of a stem [xl, xr]: the stroke runs out from the stem top, turns and hangs down (as in
    the top of f / ʃ / ɓ ɗ ƙ).  curl = 'right' or 'left'."""
    M = c.M; sw = xr - xl
    th = 0.92 * M.Hh
    Lh = Lh_k * sw; xe = xr + Lh; R2 = Rk * sw; tv = tv_k * sw
    D = R2 + drop_k * sw
    ys = ytop - D - 30 if stem else ytop - th
    cmds = [("M", xl, ys), ("L", xl, ytop), ("L", xe - R2, ytop), qarc((xe - R2, ytop), (xe, ytop - R2), (xe - R2, ytop - R2)),
            ("L", xe, ytop - D), ("L", xe - tv, ytop - D), ("L", xe - tv, ytop - R2),
            qarc((xe - tv, ytop - R2), (xe - R2, ytop - th), (xe - R2, ytop - R2)), ("L", xr, ytop - th), ("L", xr, ys)]
    cn = path(cmds, c.sign)
    if curl == "left": cn = mirror_x([cn], (xl + xr) / 2)[0]
    return cn


def with_tail(c, cp, src, y, which, curl, name=None, depth=None, Ro_k=1.35, Lh_k=0.85, yref=None):
    a, b = stem_at(c, src, yref if yref is not None else y, which)
    yb = depth if depth is not None else c.M.desc
    cs = c.ol(src) + [hook_tail(c, a, b, 40, yb, curl, Ro_k, Lh_k)]
    return finish(c, cp, cs, src, name)


def with_flag(c, cp, src, yref, which, curl, name=None, ytop=None, drop_k=0.5, xrange_=None):
    a, b = xrange_ or stem_at(c, src, yref, which)
    top = ytop if ytop is not None else c.bb(src)[3]
    cs = c.ol(src) + [hook_flag(c, a, b, top, curl, drop_k)]
    return finish(c, cp, cs, src, name)


def diag(c, p0, p1, tp):
    """Stroke from p0 to p1 with perpendicular thickness tp (butt ends)."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]; L = math.hypot(dx, dy)
    nx, ny = -dy / L * tp / 2, dx / L * tp / 2
    return poly([(p0[0] + nx, p0[1] + ny), (p1[0] + nx, p1[1] + ny), (p1[0] - nx, p1[1] - ny), (p0[0] - nx, p0[1] - ny)], c.sign)


def diag_w(c):
    """Horizontal thickness of the diagonal strokes (measured on v)."""
    r = runs(c.f, "v", 250)
    return float(r[0][1] - r[0][0])


def batch_bars(c):
    M = c.M; S = M.stem; asc, cap, xh = M.asc, M.cap, M.xh
    # Eth already exists; Đ / Ɖ share its drawing
    c.put(0x110, c.ol("Eth"), c.w("Eth"), src="Eth"); c.put(0x189, c.ol("Eth"), c.w("Eth"), src="Eth")
    yb = xh + 0.40 * (asc - xh)
    barred(c, 0x111, "d", yb, "last", 1.0, 0.45, yref=680)                 # đ
    barred(c, 0x127, "h", yb, "first", 0.45, 1.0, yref=680)                # ħ
    # Ħ : H with a bar across both stems (above the crossbar)
    hb = c.bb("H"); left = stem_at(c, "H", 600, "first"); right = stem_at(c, "H", 600, "last")
    finish(c, 0x126, c.ol("H") + [hbar(c, left[0] - 0.45 * S, right[1] + 0.45 * S, 0.74 * cap)], "H")
    # Ꟈ ꟈ : D / d with a short stroke overlay across the stem
    a, b_ = stem_at(c, "D", 300, "first")
    finish(c, 0xA7C7, c.ol("D") + [hbar(c, a - 0.7 * S, b_ + 0.7 * S, 0.5 * cap)], "D")
    a, b_ = stem_at(c, "d", 680, "last")
    finish(c, 0xA7C8, c.ol("d") + [hbar(c, a - 0.7 * S, b_ + 0.7 * S, yb)], "d")
    barred(c, 0x180, "b", yb, "first", 0.8, 0.9, yref=680)                 # ƀ
    barred(c, 0x183, "b", asc - M.bar / 2, "first", 0.9, 0.1, yref=680)    # ƃ  (topbar)
    barred(c, 0x182, "B", cap - M.bar / 2, "first", 0.9, 0.1, yref=500)    # Ƃ
    barred(c, 0x243, "B", 0.5 * cap, "first", 0.8, 0.6, yref=500)          # Ƀ
    barred(c, 0x167, "t", 0.30 * xh, "widest", 0.8, 0.8, yref=250)         # ŧ
    barred(c, 0x166, "T", 0.45 * cap, "widest", 0.8, 0.8, yref=300)        # Ŧ
    barred(c, 0x19A, "l", 0.62 * asc, "widest", 0.8, 0.8, yref=450)        # ƚ
    barred(c, 0x23D, "L", 0.45 * cap, "first", 0.8, 0.9, yref=300)         # Ƚ
    barred(c, 0x1E5, "g", 0.60 * xh, "last", 0.9, 0.5, yref=0.6 * xh)      # ǥ
    # Ǥ : G's own crossbar carried on through the stem (same thickness, so it reads as one stroke)
    rb = runs(c.f, "G", 0.48 * cap); xcb = rb[-1][0]; xst = rb[-1][1]
    vr = [r for r in vruns(c.f, "G", xcb + 0.5 * (xst - xcb) * 0.5) if r[0] < 0.48 * cap < r[1]][0]
    finish(c, 0x1E4, c.ol("G") + [rect(xcb, vr[0], xst + 1.0 * S, vr[1], c.sign)], "G")      # Ǥ
    barred(c, 0x1B5, "Z", 0.5 * cap, "widest", 1.0, 1.0)                   # Ƶ
    barred(c, 0x1B6, "z", 0.5 * xh, "widest", 1.0, 1.0)                    # ƶ
    barred(c, 0x249, "j", 0.62 * xh, "widest", 0.8, 0.8, yref=300)         # ɉ
    barred(c, 0x248, "J", 0.62 * cap, "last", 0.8, 0.8, yref=0.62 * cap)   # Ɉ
    barred(c, 0x24D, "r", 0.42 * xh, "first", 0.8, 0.8, yref=250)          # ɍ
    barred(c, 0x24C, "R", 0.26 * cap, "first", 0.8, 0.8, yref=250)         # Ɍ
    barred(c, 0x1D7D, "p", 0.35 * xh, "first", 0.8, 0.8, yref=-100)        # ᵽ
    barred(c, 0x2C63, "P", 0.38 * cap, "first", 0.8, 0.8, yref=300)        # Ᵽ
    # bars through round letters
    for cp, src, mid in ((0x19F, "O", cap / 2), (0x275, "o", xh / 2)):
        b = c.bb(src); cs = c.ol(src) + [hbar(c, b[0], b[2], mid)]
        finish(c, cp, cs, src)
    # ʝ  j without dot, crossed
    jd = [cn for cn in c.ol("j")]; body = max(jd, key=lambda k: bbox([k])[3] - bbox([k])[1])
    c.put(0x237, [body], c.w("j"), src="j")                                  # ȷ
    a, b = stem_at(c, gname(0x237), 300, "widest")
    finish(c, 0x29D, c.ol(gname(0x237)) + [hbar(c, a - 0.8 * S, b + 0.8 * S, 0.62 * xh)], gname(0x237))
    # ƛ barred lambda is added with lambda (batch_greek)
    # ɬ  l with belt
    a, b = stem_at(c, "l", 450, "widest")
    finish(c, 0x26C, c.ol("l") + [hbar(c, a, b + 1.35 * S, 0.42 * asc)], "l")
    # slashed forms: Ȼ ȼ Ⱥ ⱥ Ⱦ ⱦ  -- one slash family: same angle, same perpendicular weight
    tp = 0.60 * S; TAN = math.tan(math.radians(60.0)); DX = 1.0 / TAN       # dx per unit of dy

    def slash(p0, y1):
        return diag(c, p0, (p0[0] + (y1 - p0[1]) * DX, y1), tp)

    for cp, src, h in ((0x23B, "C", cap), (0x23C, "c", xh)):
        b = c.bb(src); xm = (b[0] + b[2]) / 2; y0, y1 = -0.08 * h, 1.08 * h
        cs = c.ol(src) + [slash((xm - (y1 - y0) * DX / 2 + 0.02 * (b[2] - b[0]), y0), y1)]
        finish(c, cp, cs, src)
    for cp, src, h in ((0x23A, "A", cap), (0x2C65, "a", xh)):
        b = c.bb(src); wd = b[2] - b[0]
        p0 = (b[0] - 0.05 * wd, b[1] - 0.02 * h)
        # run the bar up to the middle of the right-hand stroke, so it ends inside ink
        y_end = 0.95 * h
        yy = p0[1] + 0.25 * h
        while yy < 0.97 * h:
            x = p0[0] + (yy - p0[1]) * DX; r = runs(c.f, src, yy)
            if r and x >= (r[-1][0] + r[-1][1]) / 2: y_end = yy; break
            yy += 4
        finish(c, cp, c.ol(src) + [slash(p0, y_end)], src)
    for cp, src, h in ((0x23E, "T", cap), (0x2C66, "t", xh)):
        a_, bb_ = stem_at(c, src, 0.3 * h, "widest"); xc = (a_ + bb_) / 2
        ya, yb_ = 0.10 * h, 0.76 * h                                           # stays between baseline and crossbar
        cs = c.ol(src) + [slash((xc - (yb_ - ya) * DX / 2, ya), yb_)]
        finish(c, cp, cs, src)
    # ɫ Ɫ  l / L with a tilde crossing the stem
    til = c.ol("tilde"); tb = bbox(til); tw = tb[2] - tb[0]
    a, b = stem_at(c, "l", 450, "widest")
    cs = c.ol("l") + shift(til, (a + b) / 2 - (tb[0] + tb[2]) / 2, 0.50 * asc - (tb[1] + tb[3]) / 2)
    finish(c, 0x26B, cs, "l")
    a, b = stem_at(c, "L", 300, "first")
    cs = c.ol("L") + shift(til, (a + b) / 2 - (tb[0] + tb[2]) / 2, 0.50 * cap - (tb[1] + tb[3]) / 2)
    finish(c, 0x2C62, cs, "L")
    # ʘ  bullseye
    b = c.bb("o"); pcs = c.ol("period"); pb = bbox(pcs)
    k = 0.8
    pcs = affine(pcs, k, 0, 0, k, 0, 0); pb = bbox(pcs)
    dot = shift(pcs, (b[0] + b[2]) / 2 - (pb[0] + pb[2]) / 2, xh / 2 - (pb[1] + pb[3]) / 2)
    c.put(0x298, c.ol("o") + dot, c.w("o"), src="o")


# ====================================================================== hooked letters, eng, kra, misc
def drop_smallest(cs):
    k = min(range(len(cs)), key=lambda i: abs(area(cs[i])))
    return [c_ for i, c_ in enumerate(cs) if i != k]


def batch_hooks(c):
    M = c.M; S = M.stem; asc, cap, xh = M.asc, M.cap, M.xh
    # --- hooktop (flag) letters: capitals curl left, lowercase right
    with_flag(c, 0x253, "b", 680, "first", "right")                 # ɓ
    with_flag(c, 0x257, "d", 680, "last", "right")                  # ɗ
    with_flag(c, 0x199, "k", 680, "first", "right")                 # ƙ
    with_flag(c, 0x181, "B", 500, "first", "left")                  # Ɓ
    with_flag(c, 0x18A, "D", 500, "first", "left")                  # Ɗ
    with_flag(c, 0x198, "K", 500, "first", "left")                  # Ƙ
    with_flag(c, 0x1A4, "P", 500, "first", "left")                  # Ƥ
    with_flag(c, 0x1A5, "p", 300, "first", "left", ytop=xh)         # ƥ
    with_flag(c, 0x1AC, "T", 300, "widest", "left", drop_k=0.2)     # Ƭ
    with_flag(c, 0x1AD, "t", 300, "widest", "right", ytop=c.bb("t")[3], drop_k=0.0)   # ƭ
    # ɠ  g with hook at the top of its stem
    a, b = stem_at(c, "g", 0.62 * xh, "last")
    cs = c.ol("g") + [hook_flag(c, a, b, xh, "right", 0.2)]
    finish(c, 0x260, cs, "g")
    # ƈ Ƈ Ɠ  C / G with a hook at the upper terminal;  ƴ Ƴ ʋ Ʋ  hook at the right arm
    def top_at(src, x):
        v = vruns(c.f, src, x); return max(r[1] for r in v)
    for cp, src, h in ((0x188, "c", xh), (0x187, "C", cap), (0x193, "G", cap)):
        r = runs(c.f, src, h - 0.06 * h); xb = r[-1][1]
        tw = 0.85 * S; xl_ = xb - tw
        top = top_at(src, xb - tw / 2)
        finish(c, cp, c.ol(src) + [hook_flag(c, xl_, xb, top, "right", 0.0, stem=False)], src)
    for cp, src, h in ((0x1B4, "y", xh), (0x1B3, "Y", cap), (0x28B, "v", xh), (0x1B2, "V", cap), (0x2C73, "w", xh), (0x2C72, "W", cap)):
        r = runs(c.f, src, h - 6); xa, xb = r[-1]
        top = c.bb(src)[3]
        finish(c, cp, c.ol(src) + [hook_flag(c, xa, xb, top, "right", 0.0, stem=False)], src)
    # --- descending hooks: eng, retroflex, Ƒ, Ɲ ...
    desc = M.desc
    with_tail(c, 0x14B, "n", 0, "last", "left", yref=200)                           # ŋ
    with_tail(c, 0x14A, "N", 0, "last", "left", yref=300)                           # Ŋ
    with_tail(c, 0x266, "h", 0, "last", "left", yref=200)                           # ɦ
    with_tail(c, 0xA7AA, "H", 0, "last", "left", yref=300)                          # Ɦ
    with_tail(c, 0x272, "n", 0, "first", "left", yref=200)                          # ɲ
    with_tail(c, 0x19D, "N", 0, "first", "left", yref=300)                          # Ɲ
    with_tail(c, 0x191, "F", 0, "first", "left", yref=300)                          # Ƒ
    with_tail(c, 0x256, "d", 0, "last", "right", yref=200)                          # ɖ
    with_tail(c, 0x288, "t", 0, "widest", "right", yref=250)                        # ʈ
    with_tail(c, 0x1AE, "T", 0, "widest", "right", yref=300)                        # Ʈ
    with_tail(c, 0x27D, "r", 0, "first", "right", yref=200)                         # ɽ
    with_tail(c, 0x2C64, "R", 0, "first", "right", yref=250)                        # Ɽ
    # --- ĸ kra, ɩ Ɩ iota, ɑ Ɑ script a
    cs = move_nodes(c.ol("k"), lambda x, y: y > 700, 0, xh - 795)
    finish(c, 0x138, cs, "k")
    cs = move_nodes(c.ol("l"), lambda x, y: y > 700, 0, xh - c.bb("l")[3])
    finish(c, 0x269, cs, "l")
    cs = move_nodes(c.ol("l"), lambda x, y: y > 700, 0, cap - c.bb("l")[3])
    finish(c, 0x196, cs, "l")
    cs = move_nodes(c.ol("q"), lambda x, y: y < -200, 0, 267)
    finish(c, 0x251, cs, "q")
    # Ɑ: script a at cap height
    sa = c.ol(gname(0x251))
    cs = c.cap_from_lc(sa)
    finish(c, 0x2C6D, cs, gname(0x251))
    # --- glottal stops: question mark without its dot
    q = drop_smallest(c.ol("question"))
    wq = c.w("question")
    c.put(0x294, q, wq, src="question")                                             # ʔ
    c.put(0x241, q, wq, src="question")                                             # Ɂ
    cs = restyle(q, c.sign, M, xh, cap, 1.0)
    c.put(0x242, cs, wq, src="question")                                            # ɂ
    c.put(0x295, mirror_x(q, wq / 2), wq, src="question", swap=True)                # ʕ


def batch_serifed(c):
    """ɪ Ɪ (small-capital I with serifs) and ʊ Ʊ (horseshoe with flared tips)."""
    M = c.M; S = M.stem; cap, xh = M.cap, M.xh
    for cp, src, h in ((0x26A, "dotlessi", xh), (0xA7AE, "I", cap)):
        a, b = stem_at(c, src, 0.5 * h, "widest")
        e = 0.85 * S
        cs = c.ol(src) + [rect(a - e, 0, b + e, M.bar, c.sign), rect(a - e, h - M.bar, b + e, h, c.sign)]
        finish(c, cp, cs, src)
    for cp, src, h in ((0x28A, "u", xh), (0x1B1, "U", cap)):
        r = runs(c.f, src, 0.8 * h)
        (la, lb), (ra, rb) = r[0], r[-1]
        e = 0.8 * S
        cs = c.ol(src) + [rect(la - e, h - M.bar, lb, h, c.sign), rect(ra, h - M.bar, rb + e, h, c.sign)]
        finish(c, cp, cs, src)


def arc_band(cx, cy, rxo, ryo, rxi, ryi, a0, a1, sign):
    """Elliptical band (ring segment) between angles a0..a1 (degrees, counter-clockwise), radial end cuts."""
    def P(rx, ry, a): return (cx + rx * math.cos(math.radians(a)), cy + ry * math.sin(math.radians(a)))
    def seg(rx, ry, ta, tb):
        n = max(1, int(math.ceil(abs(tb - ta) / 90.0 - 1e-9)))
        out = []
        for i in range(n):
            u0 = ta + (tb - ta) * i / n; u1 = ta + (tb - ta) * (i + 1) / n
            al = 4 / 3 * math.tan(math.radians(u1 - u0) / 4)
            p0, p1 = P(rx, ry, u0), P(rx, ry, u1)
            d0 = (-rx * math.sin(math.radians(u0)), ry * math.cos(math.radians(u0)))
            d1 = (-rx * math.sin(math.radians(u1)), ry * math.cos(math.radians(u1)))
            out.append(("C", p0[0] + al * d0[0], p0[1] + al * d0[1], p1[0] - al * d1[0], p1[1] - al * d1[1], p1[0], p1[1]))
        return out
    cmds = [("M",) + P(rxo, ryo, a0)] + seg(rxo, ryo, a0, a1) + [("L",) + P(rxi, ryi, a1)] + seg(rxi, ryi, a1, a0)
    # the closing segment returns to the first point with a straight line
    return path(cmds, sign)


def ezh_frame(c, top_inset=0.10):
    """Shared construction of Ʒ and ẞ: the lower bowl (nodes 0..21 of the family's `three`, closed by a straight waist edge
    P0 -> (x21, y21)) and a diagonal whose lower end *is* a piece of that waist edge, so bowl and diagonal meet without any
    ledge.  The slope is solved so that the right end of the top bar stays `top_inset` of the bowl's width inside the bowl's
    right edge: the angled top is narrower than the bowl."""
    M = c.M
    three = c.ol("three")[0]
    L = [tuple(p) for p in three[:22]]
    zr = runs(c.f, "Z", 359); Td = float(zr[0][1] - zr[0][0])            # horizontal thickness of Z's diagonal
    z = c.ol("Z")[0]
    bar_th = z[8][1] - z[9][1]
    ytop = M.cap; yu = ytop - bar_th
    x0t, y0t = three[0][0], three[0][1]; x21, y21 = three[21][0], three[21][1]
    m = (y21 - y0t) / (x21 - x0t)
    bl = min(p[0] for p in L); br = max(p[0] for p in L)
    Rt = br - top_inset * (br - bl)
    def geom(k):
        xP1 = x0t + Td / (1 - k * m); yP1 = y0t + m * (xP1 - x0t)
        return xP1, yP1, xP1 + k * (yu - yP1)
    lo, hi = 0.02, 1.2
    for _ in range(60):
        k = (lo + hi) / 2
        if geom(k)[2] > Rt: hi = k
        else: lo = k
    xP1, yP1, _ = geom(k)
    xl = lambda y: x0t + k * (y - y0t)
    xr = lambda y: xP1 + k * (y - yP1)
    return dict(L=L, Td=Td, bar_th=bar_th, ytop=ytop, yu=yu, P0=(x0t, y0t), P1=(xP1, yP1), k=k, xl=xl, xr=xr,
                bl=bl, br=br, Rt=xr(yu))


def ezh_top_pts(F, xb0, sink=25.0):
    """Top bar + diagonal outline.  Its lower end is the bowl's waist edge (P0..P1) continued `sink` units into the bowl's
    own ink, so the two contours overlap instead of merely touching (they stay joined however the glyph is rescaled)."""
    P0, P1 = F["P0"], F["P1"]; yu, ytop = F["yu"], F["ytop"]
    return [(P0[0] + 2, P0[1] - sink), (P1[0] - 2, P1[1] - sink), P1, (F["xr"](yu), yu), (F["xr"](yu), ytop),
            (xb0, ytop), (xb0, yu), (F["xl"](yu), yu), P0]


def ezh_capital(c):
    """Ʒ : bowl of `three` + flat top bar + diagonal landing on the bowl's waist edge (see ezh_frame)."""
    F = ezh_frame(c)
    P0, P1 = F["P0"], F["P1"]; ytop, yu = F["ytop"], F["yu"]
    xb0 = F["bl"] + 0.02 * (F["br"] - F["bl"])                           # the top bar spans the width of the bowl
    poly_ = poly(ezh_top_pts(F, xb0), c.sign)
    return [F["L"], poly_], F["br"]


def batch_ezh(c):
    M = c.M; S = M.stem
    cs, xr = ezh_capital(c)
    w3 = c.w("three"); rsb3 = w3 - c.bb("three")[2]
    width = max(w3, xr + max(rsb3, 40))
    c.put(0x1B7, cs, width, src="three")                                   # Ʒ
    # ʒ : same construction fitted to the x-height with a descender
    ym = make_ymap(0, M.cap, M.desc + 8, M.xh)
    sx = 0.92
    lo = warp(cs, c.sign, ym, sx, 0, (1 - sx) * S / 2, (1 - ym.k) * M.Hh / 2)
    c.put(0x292, lo, round(width * sx), src="three")                       # ʒ
    for cp, src in ((0x1B8, gname(0x1B7)), (0x1B9, gname(0x292))):
        c.put(cp, mirror_x(c.ol(src), c.w(src) / 2), c.w(src), src=src, swap=True)   # Ƹ ƹ


def batch_misc(c):
    M = c.M; S = M.stem; asc, cap, xh = M.asc, M.cap, M.xh
    dw = diag_w(c)
    # --- Greek-derived Latin letters (π comes from lc_bold_only: the family already draws it in the Bold series)
    # λ  and ƛ
    wd = c.bb("v"); lx0, lx1 = wd[0], wd[2]
    A = ((lx0 + dw / 2, asc), (lx1 - dw / 2, 0))
    def xa(y): return A[0][0] + (A[1][0] - A[0][0]) * (asc - y) / asc
    ycut = 0.40 * asc
    cs = [poly([(A[0][0] - dw / 2, asc), (A[0][0] + dw / 2, asc), (A[1][0] + dw / 2, 0), (A[1][0] - dw / 2, 0)], c.sign),
          poly([(lx0, 0), (lx0 + dw, 0), (xa(ycut) + dw / 2, ycut + 0.0), (xa(ycut) - dw / 2 + 0.0, ycut + dw * 0.3)], c.sign)]
    c.put(0x3BB, cs, c.w("v"), src="v")
    lam = gname(0x3BB)
    cs2 = c.ol(lam) + [hbar(c, lx0 - 0.1 * S, xa(0.78 * asc) + dw / 2, 0.78 * asc)]
    finish(c, 0x19B, cs2, lam)                                          # ƛ
    # χ / ꭓ  (x with the stroke from top-left running below the baseline)
    xo = c.ol("x"); r_top = runs(c.f, "x", 470); r_bot = runs(c.f, "x", 60)
    xc_tl = (r_top[0][0] + r_top[0][1]) / 2; xc_br = (r_bot[-1][0] + r_bot[-1][1]) / 2
    sl = (xc_br - xc_tl) / (470 - 60)
    E = 0.7 * (-M.desc)
    a_, b_ = r_bot[-1]
    leg = poly([(a_ - sl * 0, 12), (b_, 12), (b_ + sl * (E + 12), -E), (a_ + sl * (E + 12), -E)], c.sign)
    cs = xo + [leg]
    finish(c, 0x3C7, cs, "x"); c.put(0xAB53, c.ol(gname(0x3C7)), c.w(gname(0x3C7)), src="x")
    # --- ɣ / Ɣ : v / Y with a stem and curled tail
    for cp, src, h in ((0x263, "v", xh), (0x194, "Y", cap)):
        a_, b_ = stem_at(c, src, 0.5 * h, "widest") if src == "Y" else (None, None)
        if src == "v":
            vb = c.bb("v"); xc = (vb[0] + vb[2]) / 2; sw = 0.85 * S
            xl_, xr_ = xc - sw / 2, xc + sw / 2
        else:
            r = runs(c.f, "Y", 150); xl_, xr_ = r[0]
        cs = c.ol(src) + [hook_tail(c, xl_, xr_, 40, M.desc, "left")]
        finish(c, cp, cs, src)
    # --- ʃ Ʃ  from integral / summation
    ig = c.ol("integral"); ib = bbox(ig)
    ym = make_ymap(ib[1], ib[3], M.desc, asc)
    cs = warp(ig, c.sign, ym, 1.0, 0, (1 - 1.0) * S / 2, (1 - ym.k) * M.Hh / 2)
    c.put(0x283, cs, c.w("integral"), src="integral")
    sm = c.ol("summation"); sb = bbox(sm)
    ym = make_ymap(sb[1], sb[3], 0, cap)
    cs = warp(sm, c.sign, ym, 1.0, 0, 0, (1 - ym.k) * M.Hh / 2)
    c.put(0x1A9, cs, c.w("summation"), src="summation")
    # --- clicks
    bar_ = c.ol("bar"); bb_ = bbox(bar_)
    ym = make_ymap(bb_[1], bb_[3], 0, cap)
    cs = warp(bar_, c.sign, ym)
    c.put(0x1C0, cs, c.w("bar"), src="bar")                              # ǀ
    gap = 1.25 * S
    c.put(0x1C1, cs + shift(cs, gap + 0.0, 0), c.w("bar") + gap, src="bar")       # ǁ
    c.put(0x1C2, c.ol("daggerdbl"), c.w("daggerdbl"), src="daggerdbl")          # ǂ
    c.put(0x1C3, c.ol("exclam"), c.w("exclam"), src="exclam")                   # ǃ
    # --- modifier letters that copy existing punctuation drawings
    # ʻ okina (turned comma): the modifier apostrophe ʼ turned 180° about its own centre, so it has the same size and height
    # as ʼ and sits with it at the top of the letters (the quoteleft hangs 43 units lower, as quotation marks do)
    _a = c.ol("uni02BC"); _b = bbox(_a)
    c.put(0x2BB, rot180(_a, (_b[0] + _b[2]) / 2, (_b[1] + _b[3]) / 2), c.w("uni02BC"), src="uni02BC")    # ʻ
    c.put(0x2C8, c.ol("quotesingle"), c.w("quotesingle"), src="quotesingle")    # ˈ
    qs = affine(c.ol("quotesingle"), 1, 0, 0.18, 1, 0, 0)
    qb = bbox(qs); qo = bbox(c.ol("quotesingle"))
    c.put(0x2B9, shift(qs, ((qo[0] + qo[2]) - (qb[0] + qb[2])) / 2, 0), c.w("quotesingle"), src="quotesingle")   # ʹ
    c.put(0x2EE, c.ol("quotedblright"), c.w("quotedblright"), src="quotedblright")                               # ˮ
    c.put(0x2D7, c.ol("hyphen"), c.w("hyphen"), src="hyphen")                                                   # ˗
    c.put(0xA789, c.ol("colon"), c.w("colon"), src="colon")                                                     # ꞉
    c.put(0xA78A, c.ol("equal"), c.w("equal"), src="equal")                                                     # ꞊
    # --- ℓ script l  : l with a hook at the top left
    a, b = stem_at(c, "l", 450, "widest")
    cs = c.ol("l") + [hook_flag(c, a, b, c.bb("l")[3], "left", 0.15)]
    finish(c, 0x2113, cs, "l")


def batch_ldot(c):
    """Ŀ ŀ (Catalan l·l): l / L with the family's middle dot beside the stem, advance widened to hold it."""
    M = c.M; f = c.f
    pc = f["periodcentered"]; pb = pc.getBounds(f); dw = pb[2] - pb[0]; cy0 = (pb[1] + pb[3]) / 2
    for cp, src in ((0x140, "l"), (0x13F, "L")):
        b = c.bb(src); base = f[src]
        if src == "l":
            left = b[2] + 0.55 * M.stem; cy = cy0
        else:
            left = b[2] - 0.30 * dw; cy = 0.50 * M.cap
        rsb = max(base.width - b[2], 45)
        width = round(max(base.width, left + dw + rsb))
        nm = gname(cp)
        write(f, nm, [], width, [cp], [(a.name, a.x, a.y) for a in base.anchors],
              [(src, (1, 0, 0, 1, 0, 0)), ("periodcentered", (1, 0, 0, 1, left - pb[0], cy - cy0))])
        join_groups(f, nm, src); c.made.append(nm)


def batch_sharp_s(c):
    """ẞ : capital sharp s with a semidomed roof (stem + rounded shoulder + flat roof) running into a diagonal that lands on
    the bowl of the family's `three` -- the zetoid form of the long-s + z ligature.  The diagonal and bowl are the same
    construction as Ʒ (ezh_frame), so both letters share one joint.  Same node structure in every master: bowl contour,
    stem rectangle, quarter-ellipse shoulder band, roof + diagonal polygon."""
    M = c.M; S = M.stem
    F = ezh_frame(c, top_inset=0.04)
    L = F["L"]; ytop, yu, bar_th = F["ytop"], F["yu"], F["bar_th"]
    # stem left edge, clear of the bowl terminal.  In the Regular masters (stem ~100) the clearance is 0.8 stem; in the Bold
    # masters (stem 150) that would make the letter far too wide next to its bowl, so there the whole letter is sized from the
    # bowl instead (ink width = 1.52 x bowl width, the proportion the Regular masters sit at, 1.48-1.54), clearance >= 0.4 stem.
    bowl_w = F["br"] - F["bl"]
    clear = 0.80 * S if S < 125 else max(0.40 * S, 0.52 * bowl_w - S)
    x0 = F["bl"] - clear - S
    rxo = ryo = 0.31 * M.cap                                             # shoulder radius
    cxd, cyd = x0 + rxo, ytop - ryo
    shoulder = arc_band(cxd, cyd, rxo, ryo, rxo - S, ryo - bar_th, 180, 90, c.sign)
    stem = rect(x0, 0, x0 + S, cyd + 2, c.sign)
    roof = poly(ezh_top_pts(F, cxd - 2), c.sign)
    cs = [L, stem, shoulder, roof]
    lsb = c.bb("germandbls")[0]
    rsb = c.w("three") - c.bb("three")[2]
    right = F["br"]
    cs = shift(cs, lsb - x0, 0)
    c.put(0x1E9E, cs, round(right - x0 + lsb + max(rsb, 40)), src="germandbls")
