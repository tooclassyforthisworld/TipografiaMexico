#!/usr/bin/env python3
"""Close glyph-set gaps between the Bold and Regular masters.

* alias glyphs missing from one weight are copied from their base glyph (soft hyphen, hyphen U+2010,
  modifier macron, bullet operator); uni2219 is re-synced everywhere to periodcentered
* uni2215 (Bold) <-> fraction (Regular) are the same designed slash: each is created in the other weight
* glyphs that cannot be completed automatically are listed in public.skipExportGlyphs so they stay in the
  sources but are not exported into the variable font
"""
import sys, os, copy
import ufoLib2
from ufoLib2.objects import Glyph
GROUPS = {"Bold": ["Serie1", "Serie1.5", "Serie2", "Serie2.5", "Serie3"],
          "Regular": ["Serie4PA", "Serie4PB", "Serie4PC", "Serie4PD", "Serie4PE"]}
ALL = GROUPS["Bold"] + GROUPS["Regular"]
SKIP = ["arrowD2", "arrowD3", "arrowD4", "arrowD5", "estimate", "germandbls", "pi", "thorn", "uni0472", "uni0473"]

def copy_outline(font, src, dst, unicodes=None):
    s = font[src]
    d = font[dst] if dst in font else font.newGlyph(dst)
    d.clearContours(); d.clearComponents()
    for c in s.contours: d.appendContour(copy.deepcopy(c))
    d.width = s.width
    if unicodes is not None: d.unicodes = unicodes

def main(src_dir):
    F = {n: ufoLib2.Font.open(os.path.join(src_dir, f"Mexico-{n}.ufo")) for n in ALL}
    for n in GROUPS["Regular"]:
        f = F[n]
        copy_outline(f, "hyphen", "uni00AD", [0xAD])
        copy_outline(f, "hyphen", "uni2010", [0x2010])
        copy_outline(f, "macron", "uni02C9", [0x2C9])
        copy_outline(f, "fraction", "uni2215", [0x2215])
    for n in GROUPS["Bold"]:
        copy_outline(F[n], "uni2215", "fraction", [0x2044])
    for n in ALL:
        copy_outline(F[n], "periodcentered", "uni2219", [0x2219])
        F[n].lib["public.skipExportGlyphs"] = SKIP
        # keep glyph order tidy: new glyphs after existing ones, identical order in every master
    order = list(F["Serie1"].glyphOrder)
    for n in ALL:
        extra = [g for g in order if g not in F[n]]
        gl = [g for g in F[n].keys()]
    allnames = []
    for n in ALL:
        for g in F[n].glyphOrder + sorted(F[n].keys()):
            if g not in allnames: allnames.append(g)
    for n in ALL:
        F[n].glyphOrder = [g for g in allnames if g in F[n]]
        F[n].save(os.path.join(src_dir, f"Mexico-{n}.ufo"), overwrite=True)
    print("ok; skipExportGlyphs =", SKIP)

if __name__ == "__main__":
    main(sys.argv[1])
