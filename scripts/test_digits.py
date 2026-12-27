#!/usr/bin/env python3
"""Digit spacing checks on the UFO masters: sidebearing evenness and minimum clearance of every pair.

For each master and each ordered pair of {digits, period, comma} (kerning applied): the smallest horizontal air between the two
shapes on the rows where both have ink must be >= MIN_CLEAR units, and the pair's optical gap (with kerning) must not exceed 1.25 x the
00 pair by more than DEV (no pair left visibly open).  Usage: test_digits.py [SOURCES_DIR]
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ufoLib2, raster_tools as R
import ast_compensation as C
from build_asturian import optical_gap

DIG = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
PUN = ["period", "comma"]
MIN_CLEAR, DEV = 20, 60
src = sys.argv[1] if len(sys.argv) > 1 else "sources"
fail = 0
for n in C.NAMES:
    f = ufoLib2.Font.open(os.path.join(src, f"Mexico-{n}.ufo")); S = C.measure(f)["S"]
    prof = {}
    for g in DIG + PUN:
        arr, x0 = R.raster(f, f[g]); b = f[g].getBounds(f)
        L, Rr = R.ink_profile(arr, x0, b[1], b[3]); prof[g] = (b, L, Rr)
    worst = (1e9, None); gaps = {}
    for a in DIG + PUN:
        for b_ in DIG + PUN:
            if a in PUN and b_ in PUN: continue
            (ba, _, Ra), (bb, Lb, _) = prof[a], prof[b_]
            lo, hi = max(ba[1], bb[1]), min(ba[3], bb[3])
            if hi <= lo: continue
            kern = f.kerning.get((a, b_), 0)
            _, ra = R.ink_profile(*R.raster(f, f[a]), lo, hi); lb, _ = R.ink_profile(*R.raster(f, f[b_]), lo, hi)
            m = min((f[a].width - r) + l + kern for r, l in zip(ra, lb) if r is not None and l is not None)
            if m < worst[0]: worst = (m, (a, b_))
            g0 = optical_gap(f, a, b_, 2.5 * S); gaps[(a, b_)] = None if g0 is None else g0 + f.kerning.get((a, b_), 0)
    med = 1.25 * optical_gap(f, 'zero', 'zero', 2.5 * S)
    bad = [(k, round(v - med)) for k, v in gaps.items() if v is not None and v - med > DEV]
    ok = worst[0] >= MIN_CLEAR and not bad
    fail += (not ok)
    print(("PASS " if ok else "FAIL ") + f"{n:9s} min clearance {worst[0]:5.1f} ({worst[1][0]}→{worst[1][1]})  target gap {med:5.1f}  outliers>{DEV}: {bad[:6]}")
print("\nFAILED" if fail else "\nALL CHECKS PASSED"); sys.exit(1 if fail else 0)
