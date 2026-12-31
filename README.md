<p align="center"><img src="documentation/banner.png" alt="Tipografía México: variable font with weight and width axes, shown on signage-colour panels with representative glyphs" width="100%"></p>

# Mexico — variable version of Tipografía México

Two-axis variable font (`wght` 400–700, `wdth` 90.8–109.1) built from the ten static masters of
[tooclassyforthisworld/TipografiaMexico](https://github.com/tooclassyforthisworld/TipografiaMexico) (SICT/SEDATU highway
signage, design Sergio Núñez Guzmán / uevo). Sources are UFO 3 + designspace, editable in Fontra; the layout follows the
standard font-project layout.

```
sources/   Mexico.designspace, config.yaml, Mexico-Serie*.ufo (10 masters), original/ (untouched upstream files)
fonts/     variable/Mexico[wdth,wght].ttf, ttf/ and otf/ (6 static instances: Condensed/Regular/Extended x Regular/Bold)
scripts/   reproducible pipeline (see below)      documentation/  banner, coverage and deviation reports
```
Rebuild: `bash scripts/build.sh` (needs `gftools`, `fontmake`, `ufoLib2`).

## Design space (measured, not assumed)
| Master | wght | wdth | | Master | wght | wdth |
|---|---|---|---|---|---|---|
| Serie1 | 700 | 109.1 | | Serie4PA | 400 | 109.1 |
| Serie1.5 | 700 | 104.6 | | Serie4PB | 400 | 104.6 |
| Serie2 | 700 | 100 | | **Serie4PC (default)** | **400** | **100** |
| Serie2.5 | 700 | 95.4 | | Serie4PD | 400 | 95.4 |
| Serie3 | 700 | 90.8 | | Serie4PE | 400 | 90.8 |

**Serie1 is the widest and Serie3 the most condensed** (H advance 750 → 534; 4PA → 4PE: 548 → 462), the opposite of the
original brief. `wdth` = mean advance of A–Z a–z 0–9 relative to each group's middle master, averaged over both groups.

## What was done to the sources
* OTF (CFF) → UFO 3, 10 masters, cubic outlines kept. `scripts/normalize_masters.py` + `harmonize_masters.py` align contour order,
  direction, start points and node structure (inserting nodes by exact curve splitting where a master had fewer).
  `fontTools.varLib.interpolatable` reports **no structural problem** on all exportable glyphs; the dot accents (`dotaccent`,
  `dotaccentcomb`, `dotbelowcomb`) were square in the Bold masters and are now the same squircle as the `i` dot in every weight.
* Source defects repaired: `minus`, hyphens, `macron`, `fraction` (intermediates were skewed/misaligned), three glyphs empty
  in intermediate masters (`Ocircumflex`, `ordfeminine`, `№`) and **Bold `á`** (base `a` shrunken/displaced in Serie1.5–3).
* Glyph-set gaps closed: soft hyphen, U+2010, U+02C9, U+2215/2044, U+2219 copied between weights.
* New glyphs (all masters, components + anchors): 21 combining marks, ~50 precomposed letters (macron/tilde/dot-below vowels, caron,
  ogonek, …), ʼ U+02BC, Ꞌ U+A78B, ꞌ U+A78C, Ɨ ɨ Ʉ ʉ. Features: `ccmp` (i→dotless before marks), `liga`, `kern`, `mark`, `mkmk`.
* **Asturian (`ast`, ALLA)**: Ḥ ḥ Ḷ ḷ (U+1E24/25/36/37, base + `dotbelowcomb` on the `bottom` anchor) and the *lletres volaes* ᵃ ᵉ ᵒ ʳ ˢ ᵘ
  (U+1D43 U+1D49 U+1D52 U+02B3 U+02E2 U+1D58). The superiors are redrawn per master with measured optical compensation (stem 65–75 % kept,
  hairlines more, open counters/apertures/ink traps, overshoot, looser sidebearings), not scaled; `º ª` are components of `ᵒ ᵃ`.
  Per-master percentages: `documentation/ast-compensation.md`; build `scripts/build_asturian.py`; checks `scripts/test_asturian.py`.
* Digit spacing evened out in all masters (the sources had irregular sidebearings and, in Bold, colliding pairs such as `01`, `12`, `71`, `1.5`): flat sides = 0.43 × stem, curved/open sides by measured openness, pair kerning recomputed. Details: `documentation/digit-spacing.md`; `scripts/fix_digit_spacing.py`, `scripts/test_digits.py`.
* Digit heights unified in all masters: flat-topped 1 4 5 7 sit on the cap height (718), round tops and bottoms overshoot by exactly what `O` overshoots in that master (previously 1 4 at 710, 5 7 at 698, round digits −11…−23 below the baseline and no overshoot on top). `scripts/fix_digit_heights.py`.
* Saltillos Ꞌ ꞌ are drawn as the stem of the `!` without its dot (same taper and node order, shortened; width tied to each master's stem), not as the quoteright; ʼ U+02BC stays an apostrophe. `ɨ` carries the `i` dot; `istroke.dotless` replaces it before a mark above (`ccmp`). `scripts/fix_dots_saltillo_istroke.py`.
* **Extended Latin coverage: 322 → 960 code points** — all Google Fonts Latin sets at 95.5–100 % (Core, Vietnamese, PriAfrican 100 %; African 98.6 %), 102 of 185 tm-Latin-MX characters. Precomposed letters, combining marks with stacking, African/IPA letters, Ʒ ẞ ð þ ŋ ə ƀ, fractions, superiors/inferiors, arrows (from the family's own `arrow1`–`5`), shapes, currency. All new glyphs are in the UFOs. Method, list of glyphs and what is not supported: `documentation/latin-coverage.md`; build `scripts/build_latin_coverage.py`; checks `scripts/test_latin_coverage.py`.
* Metrics unified (ascender 718, descender −282, cap 718, x 524, typo = hhea, lineGap 0, win 1210/500 so stacked marks do not clip, USE_TYPO_METRICS).

## Open points
1. **tm-Latin-MX is partly covered**: 102 of 185 spec characters with a Unicode value (`documentation/tm-Latin-MX-coverage.md`). The
   rest are mostly small capitals, Greek-derived letters, affricate ligatures and tack/ring diacritics. `locl` is not implemented
   (no language-specific alternates exist). Not supported from the Google Fonts sets: ₪ ₹ ₼ ₾ ℮ ɤ Ɤ Ʝ Ꞵ ꞵ Ꞷ ꞷ ᶿ ᶶ (`documentation/latin-coverage.md`).
2. Not exported (incompatible or one-weight-only): `arrowD2–D5`, `estimate`, and Bold-only `Ѳ ѳ` (listed in `public.skipExportGlyphs`).
3. Upstream `MEXICOSerie3_Espaciado_dígitos_1_y_á_corregidos.ttf` makes the digits tabular (advance 520); it exists for Serie3 only, so it
   was **not** merged (it would break the width axis). Only its `á` fix was reproduced for all Bold masters.
4. The ogonek on ǫ sits slightly detached; accents show ≤ 22 u non-linearity
   (`documentation/residual-deviations.txt`). These are design reviews, not build errors.
5. `fontbakery` was not run.

Character-set reference: Typemade/tm-Latin-MX (MIT).
