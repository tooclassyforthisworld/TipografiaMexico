#!/usr/bin/env python3
"""Write documentation/digit-spacing.md: digit sidebearings before (baseline UFOs, e.g. `git archive <rev> sources`) and after.
Usage: digit_spacing_report.py BASELINE_SOURCES_DIR [SOURCES_DIR]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ufoLib2, ast_compensation as C
from fix_digit_spacing import DIGITS, FLAT_RATIO, TARGET_RATIO
base = sys.argv[1]; cur = sys.argv[2] if len(sys.argv) > 2 else "sources"
def sbs(d, n):
    f = ufoLib2.Font.open(os.path.join(d, f"Mexico-{n}.ufo")); out = {}
    for g in DIGITS:
        b = f[g].getBounds(f); out[g] = (round(b[0]), round(f[g].width - b[2]))
    k = sum(1 for a, b_ in f.kerning if a in DIGITS and b_ in DIGITS)
    return out, k, f
L = ["# Digit spacing (sidebearings left/right, font units)\n",
     "Rule: flat sides get %.2f × the master's stem; curved/open sides less, by measured openness; pair kerning only tightens pairs "
     "whose optical gap exceeds %.2f × the `00` pair (half the excess, max −30). Applied by `scripts/fix_digit_spacing.py`; checked by "
     "`scripts/test_digits.py`.\n" % (FLAT_RATIO, TARGET_RATIO)]
for n in C.NAMES:
    o, ko, _ = sbs(base, n); c, kc, f = sbs(cur, n)
    L.append(f"## {n}  (digit–digit kerning pairs: {ko} → {kc})\n")
    L.append("| " + " | ".join(["", *[g[:2] if g != 'one' else 'one' for g in DIGITS]]) + " |")
    L.append("|---" * 11 + "|")
    L.append("| before | " + " | ".join(f"{o[g][0]}/{o[g][1]}" for g in DIGITS) + " |")
    L.append("| **after** | " + " | ".join(f"**{c[g][0]}/{c[g][1]}**" for g in DIGITS) + " |\n")
open("documentation/digit-spacing.md", "w").write("\n".join(L)); print("written documentation/digit-spacing.md")
