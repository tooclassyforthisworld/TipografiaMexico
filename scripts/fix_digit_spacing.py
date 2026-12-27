#!/usr/bin/env python3
"""Even out the sidebearings of the ten digits in every master, then re-derive their pair kerning.

Problem in the sources: digit sidebearings were irregular (Regular masters: `1` 10/45, `7` 15/-5, `0` right side
27 → 13 across the width series, `5` left 35 → 15; Bold: `4` and `7` much tighter than the rest, all Bold digits far tighter than the capitals)
and the only digit kerning was a set of −35…−95 values on `1` that compensated for them.

Rule (per master, scaled by that master's own stem S measured on `o`):
  * a flat side (stem) gets FLAT_RATIO · S  (0.43 = H sidebearing / stem in the Regular masters: 45 / 104), so the Bold masters
    keep the same proportion instead of the ~0.27·S they had;
  * a curved or open side gets  sb_flat · (1 − κ · openness),  openness = mean distance from the bbox edge to the ink over the
    digit's height, in stems (capped at 1); κ is fitted on `O` vs `H` of the master and limited to 0.20–0.35;
  * pair kerning digit-digit and digit/period/comma is then recomputed from the optical gap (mean air between the two shapes over the common
    rows, each row capped at 2.5 stems) and only pairs whose optical gap exceeds 1.25 × the `00` pair by >12 units (7, 3, 4, 1 flag…) are tightened by half the excess (rounded to 5, max −30; −60 with punctuation).
Only metrics and kerning change; outlines are translated, never edited.

Usage: fix_digit_spacing.py SOURCES_DIR
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ufoLib2
import raster_tools as R
import ast_compensation as C
from build_asturian import optical_gap

DIGITS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
CAP_STEMS = 2.5          # per-row gaps are capped at this many stems when averaging
TARGET_RATIO = 1.25      # target optical gap = 1.25 x the 0-0 pair
PUNCT = ["period", "comma"]
CAP_TOP = 718.0


def openness(font, g, S):
    arr, x0 = R.raster(font, g)
    b = g.getBounds(font)
    left, right = R.ink_profile(arr, x0, max(0.0, b[1]), min(CAP_TOP, b[3]))
    L = [min(1.0, (l - b[0]) / S) for l in left if l is not None]
    Rr = [min(1.0, (b[2] - r) / S) for r in right if r is not None]
    return sum(L) / len(L), sum(Rr) / len(Rr), b


FLAT_RATIO = 0.43


def fix_master(font, mode="S", kmin=0.20, kmax=0.35):
    S = C.measure(font)["S"]
    H = font["H"]; hb = H.getBounds(font)
    sb_H = (hb[0] + (H.width - hb[2])) / 2
    O = font["O"]; ob = O.getBounds(font)
    sb_O = (ob[0] + (O.width - ob[2])) / 2
    ol, orr, _ = openness(font, O, S)
    kappa = min(kmax, max(kmin, (1 - sb_O / sb_H) / ((ol + orr) / 2)))
    if mode == "S": sb_H = FLAT_RATIO * S
    out = {"sb_H": sb_H, "sb_O": sb_O, "kappa": kappa, "digits": {}}
    for name in DIGITS:
        g = font[name]
        o_l, o_r, b = openness(font, g, S)
        sbl = round(sb_H * (1 - kappa * o_l)); sbr = round(sb_H * (1 - kappa * o_r))
        old = (round(b[0]), round(g.width - b[2]))
        dx = sbl - b[0]
        for c in g.contours:
            for p in c.points: p.x = round(p.x + dx)
        g.width = round(sbl + (b[2] - b[0]) + sbr)
        out["digits"][name] = {"old": old, "new": (sbl, sbr), "advance": g.width}
    # pair kerning digit-digit: drop the old values, recompute from optical gaps
    for k in [k for k in font.kerning if k[0] in DIGITS and k[1] in DIGITS]: del font.kerning[k]
    cap = CAP_STEMS * S
    ref = optical_gap(font, "zero", "zero", cap)       # the family's own round-round text pair
    target = TARGET_RATIO * ref
    def kern_for(a, b, limit):
        g_ = optical_gap(font, a, b, cap)
        if g_ is None or g_ - target <= 12: return 0
        return -int(5 * round(min(limit, 0.5 * (g_ - target)) / 5))     # half correction: open shapes are only partly felt
    n = 0
    for a in DIGITS:
        for b in DIGITS:
            k = kern_for(a, b, 30)
            if k: font.kerning[(a, b)] = k; n += 1
    # decimal / thousands separators: pairs with digits aim for the same gap (max -60)
    for k in [k for k in font.kerning if (k[0] in DIGITS and k[1] in PUNCT) or (k[0] in PUNCT and k[1] in DIGITS)]: del font.kerning[k]
    for p_ in PUNCT:
        for d in DIGITS:
            for a, b in ((d, p_), (p_, d)):
                k = kern_for(a, b, 60)
                if k: font.kerning[(a, b)] = k; n += 1
    med = target
    out["kern_pairs"] = n; out["gap_median"] = med
    return out


def main(src_dir):
    report = {}
    for n in C.NAMES:
        path = os.path.join(src_dir, f"Mexico-{n}.ufo")
        f = ufoLib2.Font.open(path)
        r = fix_master(f); report[n] = r
        f.save(path, overwrite=True)
        d = r["digits"]
        print(f"{n:9s} sb_H={r['sb_H']:.0f} sb_O={r['sb_O']:.0f} kappa={r['kappa']:.2f} kern={r['kern_pairs']:3d}  " +
              " ".join(f"{k[:2]}:{v['new'][0]}/{v['new'][1]}" for k, v in d.items()))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "sources")
