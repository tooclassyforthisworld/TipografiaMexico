#!/usr/bin/env python3
"""Asturian (ALLA standard) support: Ḥ ḥ Ḷ ḷ, the superior letters ᵃ ᵉ ᵒ ʳ ˢ ᵘ and the harmonised º ª.

U+1E24 Ḥ  U+1E25 ḥ  U+1E36 Ḷ  U+1E37 ḷ          precomposed dot-below (base + dotbelowcomb on the base `bottom` anchor)
U+1D43 ᵃ  U+1D49 ᵉ  U+1D52 ᵒ  U+02B3 ʳ  U+02E2 ˢ  U+1D58 ᵘ    superior letters, redrawn per master (never scaled)
U+00BA º  U+00AA ª                                ordinals rebuilt as components of ᵒ / ᵃ (one optical system)

The superior letters are NOT a uniform scale of the lowercase.  ast_compensation.py measures every master and
derives its own parameters; this script applies them with an anisotropic scale followed by a normal offset
(vertical stems and horizontal hairlines get different thickness changes), plus overshoot gain, ink-trap opening,
terminal pull-back (open apertures) and looser sidebearings.  Only existing nodes are moved, so every master keeps
the same structure and the glyphs interpolate along both axes.

Usage: build_asturian.py SOURCES_DIR
"""
import sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ufoLib2
from ufoLib2.objects import Anchor, Component, Contour, Point
import raster_tools as R
import ast_compensation as C

# new glyph -> (codepoint, source lowercase)
SUPERIORS = {"uni1D43": (0x1D43, "a"), "uni1D49": (0x1D49, "e"), "uni1D52": (0x1D52, "o"),
             "uni02B3": (0x02B3, "r"), "uni02E2": (0x02E2, "s"), "uni1D58": (0x1D58, "u")}
DOTBELOW = {"Hdotbelow": (0x1E24, "H"), "hdotbelow": (0x1E25, "h"), "Ldotbelow": (0x1E36, "L"), "ldotbelow": (0x1E37, "l")}
ORDINALS = {"ordmasculine": "uni1D52", "ordfeminine": "uni1D43"}
DEFAULT = "Serie4PC"
CORNER_DEG = 35.0           # a node turning more than this is a corner
VERTICAL_SKIP = math.cos(math.radians(25))   # stroke ends of stems stay flat: never pulled back


# ------------------------------------------------------------------ geometry helpers
def unit(x, y):
    n = math.hypot(x, y)
    return (x / n, y / n) if n > 1e-9 else (0.0, 0.0)


def contour_pts(c):
    return [(p.x, p.y, p.type) for p in c.points]


def area(pts):
    return sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts))) / 2


def tangents(pts, i):
    """Unit tangent entering and leaving point i (walks past coincident handles)."""
    n = len(pts); x, y = pts[i][0], pts[i][1]
    k = 1
    while k < n:
        q = pts[(i - k) % n]
        if math.hypot(x - q[0], y - q[1]) > 1e-6: break
        k += 1
    t_in = unit(x - q[0], y - q[1])
    k = 1
    while k < n:
        q = pts[(i + k) % n]
        if math.hypot(q[0] - x, q[1] - y) > 1e-6: break
        k += 1
    t_out = unit(q[0] - x, q[1] - y)
    return t_in, t_out


def onc(pts, i, step):
    """Index of the next on-curve point from i in direction step."""
    n = len(pts); j = (i + step) % n
    while pts[j][2] is None and j != i: j = (j + step) % n
    return j


def classify(glyph, S_ref):
    """Corner roles from the reference master: {(contour, point): ('trap'|'terminal', long-edge direction)}."""
    contours = [contour_pts(c) for c in glyph.contours]
    big = max(contours, key=lambda p: abs(area(p)))
    sigma = 1 if area(big) > 0 else -1
    roles = {}
    for ci, pts in enumerate(contours):
        for i, (x, y, t) in enumerate(pts):
            if t is None: continue
            t_in, t_out = tangents(pts, i)
            cross = t_in[0] * t_out[1] - t_in[1] * t_out[0]
            turn = math.degrees(math.atan2(abs(cross), t_in[0] * t_out[0] + t_in[1] * t_out[1]))
            if turn < CORNER_DEG: continue
            convex = cross * sigma > 0
            if not convex:
                roles[(ci, i)] = ("trap", None); continue
            a, b = onc(pts, i, -1), onc(pts, i, +1)
            da = math.hypot(pts[a][0] - x, pts[a][1] - y); db = math.hypot(pts[b][0] - x, pts[b][1] - y)
            short, long_ = (da, db) if da < db else (db, da)
            if short < 1.5 * S_ref and long_ > 1.3 * short:
                d = t_out if db > da else (-t_in[0], -t_in[1])
                if abs(d[1]) < VERTICAL_SKIP:
                    roles[(ci, i)] = ("terminal", d)
    return roles, sigma


# ------------------------------------------------------------------ the compensating transform
def transform(src, p, roles, sigma):
    """Return contours [(x, y, type, smooth)] of `src` redrawn with parameters `p` (derive() output)."""
    sx, sy, by = p["s_x"], p["s_y"], p["b_y"]
    dx, dy = p["dx"], p["dy"]
    out = []
    for ci, c in enumerate(src.contours):
        raw = contour_pts(c)
        pts = [(x * sx, y * sy + by, t) for x, y, t in raw]            # 1. anisotropic scale
        n = len(pts)
        def normal(t):                                                  # outward from the ink
            return (t[1], -t[0]) if sigma > 0 else (-t[1], t[0])
        def dist(nv):                                                   # thickness change per side along a normal
            return dx * nv[0] ** 2 + dy * nv[1] ** 2
        vec = {}
        for i, (x, y, t) in enumerate(pts):                             # 2. mitred normal offset of on-curve nodes
            if t is None: continue
            t_in, t_out = tangents(pts, i)
            n1, n2 = normal(t_in), normal(t_out)
            d1, d2 = dist(n1), dist(n2)
            det = n1[0] * n2[1] - n1[1] * n2[0]
            if abs(det) < 0.12:                                         # smooth: plain average
                m = ((d1 * n1[0] + d2 * n2[0]) / 2, (d1 * n1[1] + d2 * n2[1]) / 2)
            else:
                m = ((d1 * n2[1] - d2 * n1[1]) / det, (n1[0] * d2 - n2[0] * d1) / det)
                lim = 2.2 * max(abs(d1), abs(d2))
                L = math.hypot(*m)
                if L > lim: m = (m[0] * lim / L, m[1] * lim / L)
            role = roles.get((ci, i))
            if role and role[0] == "trap":                              # 3. open the ink trap: crotch goes into the ink
                bis = unit(n1[0] + n2[0], n1[1] + n2[1])
                m = (m[0] - p["trap"] * bis[0], m[1] - p["trap"] * bis[1])
            elif role and role[0] == "terminal":                        # 4. pull terminals back: open the aperture
                m = (m[0] + p["pull"] * role[1][0], m[1] + p["pull"] * role[1][1])
            vec[i] = m
        res = []
        for i, (x, y, t) in enumerate(pts):
            if t is None:                                               # handles follow their on-curve node
                prev, nxt = onc(pts, i, -1), onc(pts, i, +1)
                m = vec[prev if pts[(i - 1) % n][2] is not None else nxt]   # first handle -> start node, second -> end node
            else:
                m = vec[i]
            nx_, ny_ = x + m[0], y + m[1]
            ox, oy = raw[i][0], raw[i][1]
            if oy < 0:                                                  # 5. overshoot gain (round parts below baseline)
                ny_ -= p["ov_extra"] * min(1.0, -oy / C.RULES["OV0"])
            elif oy > C.RULES["FLAT_TOP"]:
                ny_ += p["ov_extra"] * min(1.0, (oy - C.RULES["FLAT_TOP"]) / C.RULES["OV0"])
            res.append((nx_, ny_, t, c.points[i].smooth))
        out.append(res)
    return out


def side_openness(font, glyph, S_ref):
    """0 = closed side (stem / round), 1 = open side: mean distance from the bbox edge to the ink, in stems."""
    arr, x0 = R.raster(font, glyph)
    b = glyph.getBounds(font)
    left, right = R.ink_profile(arr, x0, max(0, b[1]), min(C.RULES["FLAT_TOP"], b[3]))
    L = [min(1.0, (l - b[0]) / S_ref) for l in left if l is not None]
    Rr = [min(1.0, (b[2] - r) / S_ref) for r in right if r is not None]
    return sum(L) / len(L), sum(Rr) / len(Rr)


# ------------------------------------------------------------------ per-master build
def put(font, name, cp, contours, p, sbl_o, sbr_o, open_l, open_r):
    if name in font: del font[name]
    g = font.newGlyph(name); g.unicodes = [cp]
    for pts in contours:
        c = Contour()
        for x, y, t, sm in pts: c.append(Point(round(x, 1), round(y, 1), type=t, smooth=sm))
        g.appendContour(c)
    x0, y0, x1, y1 = g.getBounds(font)
    lam, sig = C.RULES["LAMBDA"], C.RULES["SIGMA"]
    sbl = max(lam * p["s_x"] * sbl_o, sig * p["S_new"] * (1 - 0.5 * open_l))
    sbr = max(lam * p["s_x"] * sbr_o, sig * p["S_new"] * (1 - 0.5 * open_r))
    dxs = sbl - x0
    for c in g.contours:
        for pt in c.points: pt.x = round(pt.x + dxs)
        for pt in c.points: pt.y = round(pt.y)
    g.width = round(sbl + (x1 - x0) + sbr)
    return g


def build_dotbelow(font):
    for name, (cp, base) in DOTBELOW.items():
        if name in font: del font[name]
        b = font[base]; att = {a.name: (a.x, a.y) for a in b.anchors}
        mark = font["dotbelowcomb"]; ma = {a.name: (a.x, a.y) for a in mark.anchors}
        g = font.newGlyph(name); g.unicodes = [cp]; g.width = b.width
        g.components.append(Component(base))
        g.components.append(Component("dotbelowcomb", transformation=(1, 0, 0, 1, att["bottom"][0] - ma["_bottom"][0],
                                                                      att["bottom"][1] - ma["_bottom"][1])))
        for a in b.anchors:
            if a.name != "bottom": g.anchors.append(Anchor(a.x, a.y, name=a.name))
        g.anchors.append(Anchor(att["bottom"][0], att["bottom"][1] + ma["bottom"][1] - ma["_bottom"][1], name="bottom"))


DIGITS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
RIGHT_ALIAS = {"ordmasculine": "uni1D52", "ordfeminine": "uni1D43"}


def optical_gap(font, a, b, cap):
    """Mean horizontal air between glyph a and glyph b over the rows where both carry ink (each row capped)."""
    A, B = font[a], font[b]
    ra, xa = R.raster(font, A); rb, xb = R.raster(font, B)
    ba, bb = A.getBounds(font), B.getBounds(font)
    lo, hi = max(ba[1], bb[1]), min(ba[3], bb[3])
    if hi - lo < 0.5 * (bb[3] - bb[1]): return None
    _, right = R.ink_profile(ra, xa, lo, hi); left, _ = R.ink_profile(rb, xb, lo, hi)
    gaps = [min(cap, (A.width - r) + l) for r, l in zip(right, left) if r is not None and l is not None]
    return sum(gaps) / len(gaps) if gaps else None


def kern_superiors(font, p):
    """Pair kerning toward one optical gap: superior-superior and digit/period -> superior (rounded to 5)."""
    sups = list(SUPERIORS)
    for k in [k for k in font.kerning if any(x in sups or x in ORDINALS for x in k)]: del font.kerning[k]
    cap = 1.5 * p["S_new"]
    gss = {(a, b): optical_gap(font, a, b, cap) for a in sups for b in sups}
    med = sorted(v for v in gss.values() if v is not None)[len([v for v in gss.values() if v is not None]) // 2]
    rnd = lambda v: int(5 * round(v / 5))
    n = 0
    for (a, b), g in gss.items():
        if g is None: continue
        k = max(-40, min(40, rnd(med - g)))
        if abs(med - g) > 8 and k:
            font.kerning[(a, b)] = k; n += 1
    tgt = 1.15 * med
    for d in DIGITS:
        for b in sups:
            g = optical_gap(font, d, b, cap)
            if g is None: continue
            k = max(-50, min(50, rnd(tgt - g)))
            if abs(tgt - g) > 8 and k: font.kerning[(d, b)] = k; n += 1
    pr = font["period"]; pb = pr.getBounds(font)
    for b in sups:
        nat = (pr.width - pb[2]) + font[b].getBounds(font)[0]
        k = max(-50, min(0, -rnd(max(0.0, nat - tgt) / 2)))
        if k: font.kerning[("period", b)] = k; n += 1
    for o, s_ in RIGHT_ALIAS.items():                  # ordinals share the kerning of their superior twin
        for (a, b), v in list(font.kerning.items()):
            if b == s_: font.kerning[(a, o)] = v
            if a == s_ and b in sups: font.kerning[(o, b)] = v
    return n, med


def build_master(font, roles_by_glyph, sigma_by_glyph, S_ref):
    m = C.measure(font); p = C.derive(m); p["S_ref"] = m["S"]
    log = {}
    for name, (cp, base) in SUPERIORS.items():
        src = font[base]
        b = src.getBounds(font)
        cont = transform(src, p, roles_by_glyph[base], sigma_by_glyph[base])
        ol, orr = side_openness(font, src, m["S"])
        put(font, name, cp, cont, p, b[0], src.width - b[2], ol, orr)
    # ordinals: one optical system with the superior letters
    for name, sup in ORDINALS.items():
        g = font[name]; g.clearContours(); g.clearComponents(); g.clearAnchors()
        g.components.append(Component(sup)); g.width = font[sup].width
    build_dotbelow(font)
    p['kern_pairs'], p['gap_median'] = kern_superiors(font, p)
    return m, p


def main(src_dir):
    ref = ufoLib2.Font.open(os.path.join(src_dir, f"Mexico-{DEFAULT}.ufo"))
    S_ref = C.measure(ref)["S"]
    roles, sigmas = {}, {}
    for base in {b for _, b in SUPERIORS.values()}:
        roles[base], sigmas[base] = classify(ref[base], S_ref)
        kinds = {}
        for r_ in roles[base].values(): kinds[r_[0]] = kinds.get(r_[0], 0) + 1
        print(f"  corner roles {base}: {kinds}")
    report = {}
    for n in C.NAMES:
        path = os.path.join(src_dir, f"Mexico-{n}.ufo")
        f = ufoLib2.Font.open(path)
        m, p = build_master(f, roles, sigmas, S_ref)
        order = [g for g in f.glyphOrder if g in f]
        order += [g for g in list(SUPERIORS) + list(DOTBELOW) if g not in order]
        f.glyphOrder = order
        f.save(path, overwrite=True)
        report[n] = {k: round(v, 4) for k, v in {**m, **p}.items()}
        print(f"{n:9s} built  r_stem={p['r_stem']:.3f} r_hair={p['r_hair']:.3f}")
    json.dump(report, open(os.path.join(os.path.dirname(src_dir.rstrip('/')) or ".", "documentation", "ast-parameters.json"), "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "sources")
