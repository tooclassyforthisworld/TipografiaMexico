#!/usr/bin/env python3
"""Construction engine shared by the Latin-coverage scripts (lc_*.py).

Everything here works on *outlines* ("contours": lists of (x, y, type, smooth) tuples) so that a glyph can be
derived from existing drawings -- rotated, mirrored, re-proportioned with stem compensation, extended with
bars / hooks / tails / serifs -- and written back with exactly the same node structure in every master.

Rules that keep the family interpolable:
  * a recipe is run once per master and never branches on master-specific data except for *measured numbers*
    (stem, hairline, bar thickness, x positions found by raster measurement); node counts never change;
  * added structural elements are extra contours (they overlap the source drawing; overlaps are removed by the build);
  * mirrored contours are reversed so that the contour direction convention of the family is preserved.
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ufoLib2
from ufoLib2.objects import Anchor, Component, Contour, Point
import raster_tools as R
import ast_compensation as C
from build_asturian import tangents, onc, unit

NAMES = C.NAMES
GEN_KEY = "org.tipografiamexico.generated"      # lib key: glyph names created by lc_* scripts (rebuilt on every run)
K = 0.5523                                      # cubic circle constant


# ------------------------------------------------------------------------------------------ outlines
def outline(font, name):
    """Decomposed outline of a glyph as a list of contours [(x, y, type, smooth), ...]."""
    g = font[name]
    res = [[(p.x, p.y, p.type, p.smooth) for p in c.points] for c in g.contours]
    for comp in g.components:
        a, b, c_, d, e, f = comp.transformation
        sub = outline(font, comp.baseGlyph)
        res += affine(sub, a, b, c_, d, e, f)
    return res


def reverse(c):
    """Reverse a closed contour keeping the UFO segment-type semantics."""
    n = len(c)
    idx = [i for i in range(n) if c[i][2] is not None]
    newtype = {}
    for k, i in enumerate(idx):
        nxt = idx[(k + 1) % len(idx)]            # following on-curve point in the old direction
        newtype[i] = c[nxt][2]
    r = [(c[i][0], c[i][1], newtype.get(i, None), c[i][3]) for i in range(n)]
    return r[::-1]


def affine(contours, a=1, b=0, c=0, d=1, e=0, f=0):
    out = []
    flip = (a * d - b * c) < 0
    for cn in contours:
        nc = [(a * x + c * y + e, b * x + d * y + f, t, s) for x, y, t, s in cn]
        out.append(reverse(nc) if flip else nc)
    return out


def shift(contours, dx=0, dy=0):
    return affine(contours, 1, 0, 0, 1, dx, dy)


def mirror_x(contours, axis):
    """Mirror left<->right about x = axis (contours reversed to keep the direction convention)."""
    return affine(contours, -1, 0, 0, 1, 2 * axis, 0)


def rot180(contours, cx, cy):
    return affine(contours, -1, 0, 0, -1, 2 * cx, 2 * cy)


def area(c):
    pts = [(p[0], p[1]) for p in c]
    return sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts))) / 2


def bbox(contours):
    xs, ys = [], []
    for c in contours:
        for x, y, t, s in c:
            xs.append(x); ys.append(y)
    return (min(xs), min(ys), max(xs), max(ys))


def outer_sign(font):
    """+1 if the family draws outer contours counter-clockwise (positive area), else -1."""
    cs = outline(font, "o")
    big = max(cs, key=lambda c: abs(area(c)))
    return 1 if area(big) > 0 else -1


def orient(c, sign):
    return c if (area(c) > 0) == (sign > 0) else reverse(c)


# ------------------------------------------------------------------------------------------ path builder
def path(cmds, sign=1):
    """Build a closed contour from ('M',x,y) ('L',x,y) ('C',x1,y1,x2,y2,x,y) commands, oriented by `sign`.
    The closing segment is a straight line unless the last command lands on the start point."""
    pts = []
    start = None
    for cmd in cmds:
        k = cmd[0]
        if k == "M":
            start = (cmd[1], cmd[2]); pts.append([start[0], start[1], "line", False])
        elif k == "L":
            pts.append([cmd[1], cmd[2], "line", False])
        elif k == "C":
            pts.append([cmd[1], cmd[2], None, False]); pts.append([cmd[3], cmd[4], None, False])
            pts.append([cmd[5], cmd[6], "curve", True])
    # drop a duplicated end point that coincides with the start
    if len(pts) > 1 and abs(pts[-1][0] - start[0]) < 1e-6 and abs(pts[-1][1] - start[1]) < 1e-6 and pts[-1][2] == "line":
        pts.pop()
    c = [tuple(p) for p in pts]
    return orient(c, sign)


def rect(x0, y0, x1, y1, sign=1):
    return path([("M", x0, y0), ("L", x1, y0), ("L", x1, y1), ("L", x0, y1)], sign)


def poly(points, sign=1):
    cmds = [("M",) + tuple(points[0])] + [("L",) + tuple(p) for p in points[1:]]
    return path(cmds, sign)


def arc(p0, p1, center, sign_turn=1):
    """Quarter-circle cubic from p0 to p1 about center (both at 90 degrees apart). Returns ('C', ...)."""
    cx, cy = center
    v0 = (p0[0] - cx, p0[1] - cy); v1 = (p1[0] - cx, p1[1] - cy)
    # tangent directions: rotate radius vectors by +/-90 deg
    t0 = (-v0[1], v0[0]) if sign_turn > 0 else (v0[1], -v0[0])
    t1 = (-v1[1], v1[0]) if sign_turn > 0 else (v1[1], -v1[0])
    return ("C", p0[0] + K * t0[0], p0[1] + K * t0[1], p1[0] - K * t1[0], p1[1] - K * t1[1], p1[0], p1[1])


def qarc(p0, p1, c):
    """Quarter ellipse from p0 to p1 about centre c (axis-aligned): returns a ('C', ...) command."""
    return ("C", p0[0] + K * (p1[0] - c[0]), p0[1] + K * (p1[1] - c[1]),
            p1[0] + K * (p0[0] - c[0]), p1[1] + K * (p0[1] - c[1]), p1[0], p1[1])


def ellipse(cx, cy, rx, ry, sign=1):
    pts = [("M", cx + rx, cy)]
    quads = [((cx + rx, cy), (cx, cy + ry)), ((cx, cy + ry), (cx - rx, cy)),
             ((cx - rx, cy), (cx, cy - ry)), ((cx, cy - ry), (cx + rx, cy))]
    for (a, b) in quads:
        # ellipse as scaled circle arc
        t0 = (-(a[1] - cy) * rx / ry, (a[0] - cx) * ry / rx)
        t1 = (-(b[1] - cy) * rx / ry, (b[0] - cx) * ry / rx)
        pts.append(("C", a[0] + K * t0[0], a[1] + K * t0[1], b[0] - K * t1[0], b[1] - K * t1[1], b[0], b[1]))
    return path(pts, sign)


# ------------------------------------------------------------------------------------------ measurements
def runs(font, name, y):
    g = font[name]
    arr, x0 = R.raster(font, g)
    return R.hrun(arr, x0, y)


def vruns(font, name, x):
    g = font[name]
    arr, x0 = R.raster(font, g)
    return R.vrun(arr, x0, x)


class Metrics:
    """Per-master numbers every recipe may use (all measured on the master's own drawings)."""
    def __init__(self, font):
        self.font = font
        m = C.measure(font)
        self.S = float(m["S"]); self.Hh = float(m["Hh"])
        self.xh = 532.0; self.cap = 718.0
        self.asc = float(font["l"].getBounds(font)[3])
        self.desc = float(font["p"].getBounds(font)[1])
        hb = font["hyphen"].getBounds(font)
        self.bar = float(hb[3] - hb[1])                       # horizontal bar thickness (hyphen)
        self.bar_mid = (hb[3] + hb[1]) / 2
        self.stem = self._stem()
        self.sign = outer_sign(font)
        self.ov = 14.0

    def _stem(self):
        r = runs(self.font, "I", 300)
        return float(r[0][1] - r[0][0])

    def stem_run(self, name, y):
        """(x0, x1) of the widest ink run of glyph `name` at height y (used to find stems)."""
        r = runs(self.font, name, y)
        return max(r, key=lambda t: t[1] - t[0]) if r else None


# ------------------------------------------------------------------------------------------ stem-keeping warp
def make_ymap(src_base, src_top, dst_base, dst_top):
    """Piecewise map: [src_base, src_top] -> [dst_base, dst_top] linearly; overshoots keep their size."""
    k = (dst_top - dst_base) / (src_top - src_base)
    def f(y):
        if y < src_base: return dst_base + (y - src_base)
        if y > src_top: return dst_top + (y - src_top)
        return dst_base + (y - src_base) * k
    f.k = k
    return f


def warp(contours, sign, ymap=None, sx=1.0, ex=0.0, dx=0.0, dy=0.0):
    """Scale (x by sx + ex, y by ymap) then offset every on-curve node along its mitred normal by
    dx on vertical strokes and dy on horizontal strokes (positive = thicker) -- the stem-keeping transform."""
    ymap = ymap or (lambda y: y)
    out = []
    for c in contours:
        pts = [(x * sx + ex, ymap(y), t, s) for x, y, t, s in c]
        n = len(pts)
        def normal(t): return (t[1], -t[0]) if sign > 0 else (-t[1], t[0])
        def dist(nv): return dx * nv[0] ** 2 + dy * nv[1] ** 2
        vec = {}
        for i, (x, y, t, s) in enumerate(pts):
            if t is None: continue
            t_in, t_out = tangents(pts, i)
            n1, n2 = normal(t_in), normal(t_out)
            d1, d2 = dist(n1), dist(n2)
            det = n1[0] * n2[1] - n1[1] * n2[0]
            if abs(det) < 0.12:
                m = ((d1 * n1[0] + d2 * n2[0]) / 2, (d1 * n1[1] + d2 * n2[1]) / 2)
            else:
                m = ((d1 * n2[1] - d2 * n1[1]) / det, (n1[0] * d2 - n2[0] * d1) / det)
                lim = 2.2 * max(abs(d1), abs(d2), 1e-9)
                L = math.hypot(*m)
                if L > lim: m = (m[0] * lim / L, m[1] * lim / L)
            vec[i] = m
        res = []
        for i, (x, y, t, s) in enumerate(pts):
            if t is None:
                prev, nxt = onc(pts, i, -1), onc(pts, i, +1)
                m = vec[prev if pts[(i - 1) % n][2] is not None else nxt]
            else:
                m = vec[i]
            res.append((x + m[0], y + m[1], t, s))
        out.append(res)
    return out


def restyle(contours, sign, M, new_h, src_h, sx, r_stem=1.0, r_hair=None, src_base=0.0, dst_base=0.0,
            src_top=None):
    """Re-proportion `contours`: flat height src_h -> new_h (base at dst_base), width x sx, keeping r_stem of the
    stem weight and r_hair of the hairline weight (1 = unchanged weight)."""
    r_hair = r_stem if r_hair is None else r_hair
    ym = make_ymap(src_base, src_top if src_top is not None else src_h, dst_base, dst_base + new_h)
    dx = (r_stem - sx) * M.S / 2
    dy = (r_hair - ym.k) * M.Hh / 2
    return warp(contours, sign, ym, sx, 0.0, dx, dy)


def sup_retention(M):
    """Stem / hairline retention for reduced-size forms, from this master's counter room (same rule as the volaes)."""
    mm = C.measure(M.font); p = C.derive(mm)
    return p["r_stem"], p["r_hair"]


# ------------------------------------------------------------------------------------------ writing glyphs
def registry(font):
    return set(font.lib.get(GEN_KEY, []))


def register(font, name):
    s = registry(font); s.add(name); font.lib[GEN_KEY] = sorted(s)


def write(font, name, contours, width, cps=None, anchors=None, components=None, gen=True):
    """(Re)create glyph `name` from contours (+ optional components [(base, (a,b,c,d,e,f))])."""
    if name in font: del font[name]
    g = font.newGlyph(name)
    if cps: g.unicodes = list(cps)
    for cn in contours:
        c = Contour()
        for x, y, t, s in cn: c.append(Point(round(float(x), 1), round(float(y), 1), type=t, smooth=bool(s) and t is not None))
        g.appendContour(c)
    for base, tr in (components or []):
        g.components.append(Component(base, transformation=tr))
    g.width = round(width)
    for (an, ax, ay) in (anchors or []): g.anchors.append(Anchor(round(float(ax)), round(float(ay)), name=an))
    if gen: register(font, name)
    return g


def lsb_rsb(font, name):
    b = font[name].getBounds(font)
    return b[0], font[name].width - b[2]


def fit_width(contours, lsb, rsb):
    """Shift contours so the left side-bearing is `lsb`; return (contours, advance width)."""
    x0, _, x1, _ = bbox(contours)
    dx = lsb - x0
    return shift(contours, dx, 0), round(lsb + (x1 - x0) + rsb)


def join_groups(font, new, src, swap=False):
    """Give `new` the kerning groups of `src` (swap=True for mirrored / rotated forms: left<->right)."""
    for gr, members in list(font.groups.items()):
        if src not in members or new in members: continue
        if swap:
            if gr.startswith("public.kern1."): gr2 = "public.kern2." + gr[len("public.kern1."):]
            elif gr.startswith("public.kern2."): gr2 = "public.kern1." + gr[len("public.kern2."):]
            else: continue
            if gr2 in font.groups: font.groups[gr2].append(new)
        elif gr.startswith(("public.kern1.", "public.kern2.")):
            members.append(new)


def open_masters(src_dir):
    return {n: ufoLib2.Font.open(os.path.join(src_dir, f"Mexico-{n}.ufo")) for n in NAMES}
