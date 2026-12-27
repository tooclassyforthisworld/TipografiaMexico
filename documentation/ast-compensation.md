# Asturian superior letters: per-master optical compensation

`ᵃ ᵉ ᵒ ʳ ˢ ᵘ` (U+1D43 U+1D49 U+1D52 U+02B3 U+02E2 U+1D58) and the ordinals `º ª` are **not** scaled copies of the lowercase. Each master is measured (stem S and hairline Hh of `o`, counter width/height) and gets its own parameters, because the room to thicken strokes and open traps differs between a Regular and a Bold, and between wide and condensed cuts: the counter/stem ratio of `o` runs from 2.56 (Serie4PA) down to 1.41 (Serie3). `º` and `ª` are components of `ᵒ` and `ᵃ`, so all eight share one optical system.

The family has two weight masters (Regular 400, Bold 700); there is no Black. Instances between masters interpolate these values linearly; `scripts/test_asturian.py` verifies the retention at wght 400/550/700 × wdth 90.8/100/109.1 (`documentation/ast-test-report.txt`).

## Per-master compensation

Percentages are relative to the original lowercase stroke (100 % = same thickness as in `o`). δx / δy are the normal offsets per side, in font units, applied after the anisotropic scale.

| Master | wght | stem S | hairline Hh | counter/S | **stem kept** | **hairline kept** | contrast S/H → | scale x | scale y | δx | δy | width gain | overshoot | ink-trap depth | terminal pull-back |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Serie1 | 700 | 139 | 117 | 1.92 | **69.7 %** | **77.0 %** | 1.19 → 1.08 | 60.4 % | 54.4 % | +6.5 | +13.2 | +6.1 % | 9.9 | 11.4 (11.7 % of stem) | 11.8 |
| Serie1.5 | 700 | 136 | 115 | 1.80 | **68.7 %** | **75.5 %** | 1.18 → 1.07 | 60.6 % | 54.9 % | +5.5 | +11.8 | +5.9 % | 10.0 | 10.5 (11.3 % of stem) | 10.4 |
| Serie2 | 700 | 132 | 114 | 1.67 | **67.5 %** | **73.8 %** | 1.17 → 1.07 | 60.7 % | 55.5 % | +4.5 | +10.4 | +5.6 % | 10.1 | 9.7 (10.9 % of stem) | 8.9 |
| Serie2.5 | 700 | 128 | 112 | 1.56 | **66.5 %** | **72.2 %** | 1.15 → 1.06 | 60.8 % | 56.0 % | +3.7 | +9.0 | +5.3 % | 10.2 | 8.9 (10.5 % of stem) | 7.6 |
| Serie3 | 700 | 126 | 110 | 1.41 | **65.1 %** | **70.5 %** | 1.15 → 1.06 | 60.8 % | 56.5 % | +2.8 | +7.7 | +4.7 % | 10.3 | 8.2 (10.1 % of stem) | 6.3 |
| Serie4PA | 400 | 104 | 86 | 2.56 | **75.0 %** | **83.4 %** | 1.20 → 1.08 | 61.2 % | 54.7 % | +7.2 | +12.4 | +8.6 % | 10.0 | 7.5 (9.6 % of stem) | 11.7 |
| Serie4PB | 400 | 103 | 87 | 2.43 | **74.4 %** | **82.0 %** | 1.18 → 1.07 | 61.4 % | 55.0 % | +6.7 | +11.8 | +8.7 % | 10.0 | 7.3 (9.5 % of stem) | 11.1 |
| Serie4PC | 400 | 102 | 86 | 2.27 | **72.9 %** | **80.4 %** | 1.19 → 1.07 | 61.5 % | 55.3 % | +5.9 | +10.9 | +8.4 % | 10.1 | 6.9 (9.3 % of stem) | 10.0 |
| Serie4PD | 400 | 102 | 87 | 2.13 | **71.7 %** | **78.4 %** | 1.17 → 1.07 | 61.5 % | 55.7 % | +5.1 | +9.9 | +8.1 % | 10.1 | 6.6 (9.1 % of stem) | 9.0 |
| Serie4PE | 400 | 100 | 87 | 1.99 | **70.3 %** | **76.5 %** | 1.16 → 1.06 | 61.6 % | 56.1 % | +4.4 | +8.9 | +7.7 % | 10.2 | 6.2 (8.8 % of stem) | 8.0 |

## Rules and constants (`scripts/ast_compensation.py`)

- Superior flat x-height: 316 units, sitting on the cap height (718); overshoot gain 1.3× the scaled overshoot.
- Stem retention: 65–75 % of the original stem, picked per master from its counter/stem ratio (1.4 → low end, 2.5 → high end): narrow-counter Bold masters keep less so the counters do not close.
- Hairlines keep a larger share than stems: contrast is reduced to 40 % of the original excess (S/Hh − 1).
- Horizontal proportions widen only as much as needed for the counter to keep 1.02× the counter of a geometric scale.
- Ink traps: concave junction nodes (r, s, u, a, e) move into the ink by κ·stem, κ = 0.08–0.18 growing with stem/size.
- Apertures: terminals that face an opening (e, s, r, a) are pulled back 1.2× the offset; stem ends stay flat.
- Sidebearings: max(1.35 × scaled original, 0.55 × new stem), the floor halved on open sides; then kerning toward one optical gap (superior–superior, digit/period → superior) per master.
- Only existing nodes move: contour count, order, direction and node count are identical in all ten masters.
- The parameters used are also stored in `documentation/ast-parameters.json`.

Rebuild: `python3 scripts/build_asturian.py sources && python3 scripts/ast_report.py && bash scripts/build.sh`.
