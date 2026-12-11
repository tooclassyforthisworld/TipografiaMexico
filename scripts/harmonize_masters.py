#!/usr/bin/env python3
"""Make glyph outlines point-compatible across masters.

1. fill_empty_intermediates(): glyphs that are empty in intermediate masters of a width group
   are rebuilt by linear interpolation of that group's two extreme masters (the family is a
   linear width interpolation: measured deviation <= 1 unit).
2. harmonize(): for contours with different segment counts, align segments with a cyclic DP and
   insert the missing nodes by splitting the neighbouring segment (exact de Casteljau split);
   line/curve mismatches are resolved by promoting the line to an exact cubic.

Usage: harmonize_masters.py SOURCES_DIR
"""
import sys, os, math
import numpy as np
import ufoLib2
from ufoLib2.objects import Point

GROUPS = {"Bold": ["Serie1", "Serie1.5", "Serie2", "Serie2.5", "Serie3"],
          "Regular": ["Serie4PA", "Serie4PB", "Serie4PC", "Serie4PD", "Serie4PE"]}
ALL = GROUPS["Bold"] + GROUPS["Regular"]
REF = "Serie4PC"

# ---------- segment model ----------
class Seg:
    __slots__ = ("type", "offs", "end", "smooth")
    def __init__(self, type, offs, end, smooth=False):
        self.type, self.offs, self.end, self.smooth = type, offs, end, smooth

def parse(contour):
    pts = list(contour.points)
    first = next(i for i, p in enumerate(pts) if p.type is not None)
    pts = pts[first:] + pts[:first]
    segs, offs = [], []
    for p in pts[1:] + [pts[0]]:
        if p.type is None:
            offs.append((p.x, p.y))
        else:
            segs.append(Seg(p.type, offs, (p.x, p.y), p.smooth)); offs = []
    return [segs[-1]] + segs[:-1]   # seg j arrives at on-curve j; seg 0 is the closing segment

def build(segs, contour):
    contour.clear()
    s0 = segs[0]
    contour.append(Point(s0.end[0], s0.end[1], type=s0.type, smooth=s0.smooth))
    for s in segs[1:]:
        for o in s.offs:
            contour.append(Point(o[0], o[1], type=None))
        contour.append(Point(s.end[0], s.end[1], type=s.type, smooth=s.smooth))
    for o in s0.offs:
        contour.append(Point(o[0], o[1], type=None))

def start_of(segs, j):
    return segs[j - 1].end

def lerp(a, b, t): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)

def split_seg(start, seg, t):
    if seg.type == "line":
        m = lerp(start, seg.end, t)
        return Seg("line", [], m), Seg("line", [], seg.end, seg.smooth)
    p0, c1, c2, p3 = start, seg.offs[0], seg.offs[1], seg.end
    a, b, c = lerp(p0, c1, t), lerp(c1, c2, t), lerp(c2, p3, t)
    d, e = lerp(a, b, t), lerp(b, c, t)
    m = lerp(d, e, t)
    return Seg("curve", [a, d], m), Seg("curve", [e, c], p3, seg.smooth)

def to_curve(start, seg):
    if seg.type == "curve": return seg
    return Seg("curve", [lerp(start, seg.end, 1 / 3), lerp(start, seg.end, 2 / 3)], seg.end, seg.smooth)

def sample(start, seg, n=120):
    ts = np.linspace(0, 1, n)
    if seg.type == "line":
        return [lerp(start, seg.end, t) for t in ts]
    p0, c1, c2, p3 = map(np.array, (start, seg.offs[0], seg.offs[1], seg.end))
    return [tuple((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * c1 + 3 * (1 - t) * t ** 2 * c2 + t ** 3 * p3) for t in ts]

def bbox(segs):
    P = np.array([s.end for s in segs] + [o for s in segs for o in s.offs], float)
    return P.min(0), P.max(0)

def norm(pt, box):
    lo, hi = box; size = np.where(hi - lo == 0, 1, hi - lo)
    return (np.array(pt) - lo) / size

def denorm(npt, box):
    lo, hi = box; size = np.where(hi - lo == 0, 1, hi - lo)
    return lo + np.array(npt) * size

# ---------- alignment ----------
GAP = 0.30
TYPE_PEN = 0.04

def align(A, B):
    """cyclic alignment forcing A0<->B_r. Returns columns [(ia|None, jb|None)] starting with (0, r)."""
    ba, bb = bbox(A), bbox(B)
    ea = [norm(s.end, ba) for s in A]; eb = [norm(s.end, bb) for s in B]
    best = None
    ma, mb = len(A), len(B)
    for r in range(mb):
        # B order starting at r
        order = [(r + k) % mb for k in range(mb)]
        INF = 1e18
        D = np.full((ma + 1, mb + 1), INF); D[1, 1] = np.linalg.norm(ea[0] - eb[order[0]]) + (0 if A[0].type == B[order[0]].type else TYPE_PEN)
        bp = {}
        for i in range(1, ma + 1):
            for j in range(1, mb + 1):
                if i == 1 and j == 1: continue
                cands = []
                if i > 1 and j > 1:
                    c = np.linalg.norm(ea[i - 1] - eb[order[j - 1]]) + (0 if A[i - 1].type == B[order[j - 1]].type else TYPE_PEN)
                    cands.append((D[i - 1, j - 1] + c, (i - 1, j - 1)))
                if i > 1: cands.append((D[i - 1, j] + GAP, (i - 1, j)))
                if j > 1: cands.append((D[i, j - 1] + GAP, (i, j - 1)))
                if cands:
                    v, prev = min(cands, key=lambda x: x[0]); D[i, j] = v; bp[(i, j)] = prev
        if best is None or D[ma, mb] < best[0]:
            best = (D[ma, mb], r, dict(bp), order)
    cost, r, bp, order = best
    cols = []; i, j = ma, mb
    while (i, j) != (1, 1):
        pi, pj = bp[(i, j)]
        cols.append((i - 1 if pi != i else None, order[j - 1] if pj != j else None))
        i, j = pi, pj
    cols.append((0, order[0]))
    cols.reverse()
    return cols, cost

def harmonize_pair(A, B):
    """Return new (A', B') with identical segment structure."""
    cols, cost = align(A, B)
    ba, bb = bbox(A), bbox(B)
    out = {}
    for side, S, O, bs, bo, idx in (("A", A, B, ba, bb, 0), ("B", B, A, bb, ba, 1)):
        oidx = 1 - idx
        newS = []
        run = []   # other-side segs for columns where S has no segment
        for col in cols:
            s_i, o_i = col[idx], col[oidx]
            if s_i is None:
                run.append(O[o_i]); continue
            seg = S[s_i]; start = start_of(S, s_i)
            if run:
                # split seg into len(run)+1 pieces at points near the other side's run ends
                targets = [denorm(norm(r.end, bo), bs) for r in run]
                pts = sample(start, seg, 400)
                ts = []
                lo_t = 0.0
                for tg in targets:
                    d = [np.linalg.norm(np.array(p) - tg) if k / 399 > lo_t + 0.01 else 1e18 for k, p in enumerate(pts)]
                    t = int(np.argmin(d)) / 399
                    t = min(max(t, lo_t + 0.02), 0.98); ts.append(t); lo_t = t
                pieces = []; cur_start, cur = start, seg; prev_t = 0.0
                for t in ts:
                    tl = (t - prev_t) / (1 - prev_t)
                    first, rest = split_seg(cur_start, cur, tl)
                    pieces.append(first); cur_start, cur = first.end, rest; prev_t = t
                pieces.append(cur)
                newS.extend(pieces); run = []
            else:
                newS.append(seg)
        if run:
            # tail run wraps cyclically into column 0: split that first segment; leading pieces go to the end
            s0 = cols[0][idx]
            seg, start = S[s0], start_of(S, s0)
            targets = [denorm(norm(r.end, bo), bs) for r in run]
            pts = sample(start, seg, 400)
            ts, lo_t = [], 0.0
            for tg in targets:
                d = [np.linalg.norm(np.array(p) - tg) if k / 399 > lo_t + 0.01 else 1e18 for k, p in enumerate(pts)]
                t = min(max(int(np.argmin(d)) / 399, lo_t + 0.02), 0.98); ts.append(t); lo_t = t
            pieces, cur_start, cur, prev_t = [], start, seg, 0.0
            for t in ts:
                first, rest = split_seg(cur_start, cur, (t - prev_t) / (1 - prev_t))
                pieces.append(first); cur_start, cur, prev_t = first.end, rest, t
            pieces.append(cur)
            newS = [pieces[-1]] + newS[1:] + pieces[:-1]
        out[side] = newS
    A2, B2 = out["A"], out["B"]
    assert len(A2) == len(B2), (len(A2), len(B2))
    # line/curve promotion
    for k in range(len(A2)):
        if A2[k].type != B2[k].type:
            if A2[k].type == "line": A2[k] = to_curve(start_of(A2, k), A2[k])
            else: B2[k] = to_curve(start_of(B2, k), B2[k])
    return A2, B2, cost

def contour_sig(segs): return [(s.type) for s in segs]

def harmonize_glyph(fonts, name, ref_name=REF):
    """Make contour structure identical in all masters having `name` non-empty. Returns True if all equal."""
    masters = [n for n in ALL if name in fonts[n] and fonts[n][name].contours]
    if len(masters) < 2: return None
    nC = {len(fonts[n][name].contours) for n in masters}
    if len(nC) != 1: return False
    refm = ref_name if ref_name in masters else masters[0]
    for _ in range(4):
        changed = False
        for ci in range(nC.pop() if False else len(fonts[refm][name].contours)):
            segsets = {n: parse(fonts[n][name].contours[ci]) for n in masters}
            for n in masters:
                if n == refm: continue
                A, B = segsets[refm], segsets[n]
                if contour_sig(A) == contour_sig(B): continue
                A2, B2, _ = harmonize_pair(A, B)
                segsets[refm], segsets[n] = A2, B2
                build(A2, fonts[refm][name].contours[ci]); build(B2, fonts[n][name].contours[ci])
                changed = True
        if not changed: break
    ok = all(len({tuple(contour_sig(parse(fonts[n][name].contours[ci]))) for n in masters}) == 1
             for ci in range(len(fonts[refm][name].contours)))
    return ok

# ---------- empties ----------
def interpolate_into(fonts, group, name):
    ends = (fonts[group[0]], fonts[group[-1]])
    a, b = ends[0][name], ends[1][name]
    if len(a.contours) != len(b.contours): return False
    for ca, cb in zip(a.contours, b.contours):
        if [p.type for p in ca.points] != [p.type for p in cb.points]: return False
    for k, n in enumerate(group[1:-1], start=1):
        t = k / (len(group) - 1)
        g = fonts[n][name] if name in fonts[n] else fonts[n].newGlyph(name)
        g.clearContours(); g.clearComponents()
        for ca, cb in zip(a.contours, b.contours):
            c = ufoLib2.objects.Contour()
            for pa, pb in zip(ca.points, cb.points):
                c.append(Point(pa.x + (pb.x - pa.x) * t, pa.y + (pb.y - pa.y) * t, type=pa.type, smooth=pa.smooth))
            g.appendContour(c)
        g.width = round(a.width + (b.width - a.width) * t)
        g.unicodes = list(a.unicodes)
    return True

def main(src):
    fonts = {n: ufoLib2.Font.open(os.path.join(src, f"Mexico-{n}.ufo")) for n in ALL}
    names = sorted(set().union(*[set(f.keys()) for f in fonts.values()]))
    filled = []
    for gname in names:
        for grp in GROUPS.values():
            if all(gname in fonts[n] for n in (grp[0], grp[-1])) and fonts[grp[0]][gname].contours and fonts[grp[-1]][gname].contours:
                empties = [n for n in grp[1:-1] if gname not in fonts[n] or not fonts[n][gname].contours]
                if empties and interpolate_into(fonts, grp, gname):
                    filled.append((gname, empties))
    print("filled by interpolation:", filled)
    bad = []
    for gname in names:
        r = harmonize_glyph(fonts, gname)
        if r is False: bad.append(gname)
    print("could not harmonize automatically:", bad)
    for n, f in fonts.items():
        f.save(os.path.join(src, f"Mexico-{n}.ufo"), overwrite=True)

if __name__ == "__main__":
    main(sys.argv[1])
