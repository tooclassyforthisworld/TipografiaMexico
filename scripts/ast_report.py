#!/usr/bin/env python3
"""Write documentation/ast-compensation.md from documentation/ast-parameters.json (made by build_asturian.py)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ast_compensation as C

P = json.load(open("documentation/ast-parameters.json"))
RU = C.RULES
L = []
L.append("# Asturian superior letters: per-master optical compensation\n")
L.append("`ᵃ ᵉ ᵒ ʳ ˢ ᵘ` (U+1D43 U+1D49 U+1D52 U+02B3 U+02E2 U+1D58) and the ordinals `º ª` are **not** scaled copies of the "
         "lowercase. Each master is measured (stem S and hairline Hh of `o`, counter width/height) and gets its own parameters, "
         "because the room to thicken strokes and open traps differs between a Regular and a Bold, and between wide and condensed "
         "cuts: the counter/stem ratio of `o` runs from 2.56 (Serie4PA) down to 1.41 (Serie3). "
         "`º` and `ª` are components of `ᵒ` and `ᵃ`, so all eight share one optical system.\n")
L.append("The family has two weight masters (Regular 400, Bold 700); there is no Black. Instances between masters "
         "interpolate these values linearly; `scripts/test_asturian.py` verifies the retention at wght 400/550/700 × wdth 90.8/100/109.1 "
         "(`documentation/ast-test-report.txt`).\n")
L.append("## Per-master compensation\n")
L.append("Percentages are relative to the original lowercase stroke (100 % = same thickness as in `o`). "
         "δx / δy are the normal offsets per side, in font units, applied after the anisotropic scale.\n")
L.append("| Master | wght | stem S | hairline Hh | counter/S | **stem kept** | **hairline kept** | contrast S/H → | scale x | scale y | δx | δy | width gain | overshoot | ink-trap depth | terminal pull-back |")
L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for n in C.NAMES:
    p = P[n]; w = 700 if n.startswith("Serie") and not n.startswith("Serie4") else 400
    L.append(f"| {n} | {w} | {p['S']:.0f} | {p['Hh']:.0f} | {p['q']:.2f} | **{p['r_stem']*100:.1f} %** | **{p['r_hair']*100:.1f} %** | "
             f"{p['contrast0']:.2f} → {p['contrast1']:.2f} | {p['s_x']*100:.1f} % | {p['s_y']*100:.1f} % | {p['dx']:+.1f} | {p['dy']:+.1f} | "
             f"{(p['omega']-1)*100:+.1f} % | {p['ov']:.1f} | {p['trap']:.1f} ({p['kappa']*100:.1f} % of stem) | {p['pull']:.1f} |")
L.append("")
L.append("## Rules and constants (`scripts/ast_compensation.py`)\n")
L.append(f"- Superior flat x-height: {RU['T_FLAT']:.0f} units, sitting on the cap height (718); overshoot gain {RU['OV_GAIN']}× the scaled overshoot.")
L.append(f"- Stem retention: {RU['R_STEM_MIN']*100:.0f}–{RU['R_STEM_MAX']*100:.0f} % of the original stem, picked per master from its counter/stem ratio "
         f"({RU['Q_LOW']} → low end, {RU['Q_HIGH']} → high end): narrow-counter Bold masters keep less so the counters do not close.")
L.append(f"- Hairlines keep a larger share than stems: contrast is reduced to {RU['GAMMA']*100:.0f} % of the original excess (S/Hh − 1).")
L.append(f"- Horizontal proportions widen only as much as needed for the counter to keep {RU['RHO']}× the counter of a geometric scale.")
L.append(f"- Ink traps: concave junction nodes (r, s, u, a, e) move into the ink by κ·stem, κ = {RU['KAPPA_MIN']}–{RU['KAPPA_MAX']} growing with stem/size.")
L.append(f"- Apertures: terminals that face an opening (e, s, r, a) are pulled back {RU['PHI']}× the offset; stem ends stay flat.")
L.append(f"- Sidebearings: max({RU['LAMBDA']} × scaled original, {RU['SIGMA']} × new stem), the floor halved on open sides; then kerning toward one optical gap "
         "(superior–superior, digit/period → superior) per master.")
L.append("- Only existing nodes move: contour count, order, direction and node count are identical in all ten masters.")
L.append("- The parameters used are also stored in `documentation/ast-parameters.json`.\n")
L.append("Rebuild: `python3 scripts/build_asturian.py sources && python3 scripts/ast_report.py && bash scripts/build.sh`.\n")
open("documentation/ast-compensation.md", "w").write("\n".join(L))
print("written documentation/ast-compensation.md")
