#!/usr/bin/env python3
"""Compare the compiled variable font with the tm-Latin-MX V1 charset and write a Markdown report.
Usage: coverage_report.py VARIABLE_TTF CUSTOMFILTER_PLIST OUT_MD
(plist = charsets/Glyphs/CustomFilter-Latin-MX-V1.plist from https://github.com/Typemade/tm-Latin-MX, MIT)"""
import sys, plistlib, unicodedata
from fontTools.ttLib import TTFont
from glyphsLib.glyphdata import get_glyph

def main(ttf, plist, out):
    names = plistlib.load(open(plist, "rb"))[0]["list"]
    cmap = TTFont(ttf).getBestCmap()
    have, miss, nocp = [], [], []
    for n in names:
        try: u = get_glyph(n).unicode
        except Exception: u = None
        if not u: nocp.append(n); continue
        cp = int(u, 16)
        (have if cp in cmap else miss).append((n, cp))
    def row(n, cp): return f"`{n}` U+{cp:04X} {chr(cp) if unicodedata.category(chr(cp)) != 'Mn' else '◌' + chr(cp)}"
    L = ["# tm-Latin-MX coverage", "",
         f"Spec: {len(names)} glyph names; {len(have) + len(miss)} map to a Unicode value, {len(nocp)} are names without a "
         "standard Unicode value (small-cap/stacked/presentation variants, control names).", "",
         f"* Spec characters with a Unicode value present in the font: **{len(have)} / {len(have) + len(miss)}**",
         f"* Missing: **{len(miss)}** (listed below)", "",
         "## Present", "", " ".join(f"`{n}`" for n, _ in have), "",
         "## Missing (need new drawings; not composable from existing glyphs)", ""]
    blocks = {}
    for n, cp in miss:
        b = ("Combining marks" if unicodedata.category(chr(cp)) == "Mn" else
             "IPA / phonetic letters" if 0x250 <= cp <= 0x2FF or 0x1D00 <= cp <= 0x1DBF else
             "Greek" if 0x370 <= cp <= 0x3FF else "Latin extended")
        blocks.setdefault(b, []).append((n, cp))
    for b, items in blocks.items():
        L += [f"### {b} ({len(items)})", "", ", ".join(row(n, cp) for n, cp in items), ""]
    L += ["## Spec names without a standard Unicode value (not evaluated)", "", " ".join(f"`{n}`" for n in nocp[:400]), ""]
    open(out, "w", encoding="utf-8").write("\n".join(L))
    print(f"present {len(have)}  missing {len(miss)}  no-codepoint {len(nocp)} -> {out}")

if __name__ == "__main__":
    main(*sys.argv[1:4])
