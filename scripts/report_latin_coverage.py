#!/usr/bin/env python3
"""Write documentation/latin-coverage.md: coverage of the Google Fonts Latin glyph sets before / after, and the list of
code points added by Unicode block.   python3 scripts/report_latin_coverage.py"""
import json, os, subprocess, io, unicodedata, collections
import glyphsets
from fontTools.ttLib import TTFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
VF = os.path.join(ROOT, "fonts", "variable", "Mexico[wdth,wght].ttf")
before = json.load(open(os.path.join(HERE, "latin_coverage_before.json")))
cm = TTFont(VF).getBestCmap()
old = set(json.loads(subprocess.check_output(["git", "-C", ROOT, "show", "2c08d66:fonts/variable/Mexico[wdth,wght].ttf"]).decode("latin1") if False else "[]"))
tt_old = TTFont(io.BytesIO(subprocess.check_output(["git", "-C", ROOT, "show", "2c08d66:fonts/variable/Mexico[wdth,wght].ttf"])))
old = set(tt_old.getBestCmap())
new = sorted(set(cm) - old)
lines = ["# Latin coverage", "",
         f"Encoded code points: **{len(old)} → {len(cm)}** ({len(new)} added; glyphs {tt_old['maxp'].numGlyphs} → {TTFont(VF)['maxp'].numGlyphs}).", "",
         "## Google Fonts Latin glyph sets", "", "| Set | Before | After | Still missing |", "|---|---|---|---|"]
for n in ["GF_Latin_Kernel", "GF_Latin_Core", "GF_Latin_Plus", "GF_Latin_Beyond", "GF_Latin_Vietnamese", "GF_Latin_African", "GF_Latin_PriAfrican"]:
    cps = glyphsets.unicodes_per_glyphset(n); miss = [c for c in cps if c not in cm]
    b = before[n]
    lines.append(f"| {n} | {b['have']}/{b['total']} ({100 * b['have'] / b['total']:.1f}%) | {len(cps) - len(miss)}/{len(cps)} ({100 * (len(cps) - len(miss)) / len(cps):.1f}%) | "
                 + (", ".join(f"U+{c:04X} {unicodedata.name(chr(c), '?').title()}" for c in miss) or "—") + " |")
lines += ["", "## Code points added, by block", ""]
blocks = collections.defaultdict(list)
def block(c):
    for lo, hi, nm in ((0x80, 0xFF, "Latin-1 Supplement"), (0x100, 0x17F, "Latin Extended-A"), (0x180, 0x24F, "Latin Extended-B"), (0x250, 0x2AF, "IPA Extensions"),
                       (0x2B0, 0x2FF, "Spacing Modifier Letters"), (0x300, 0x36F, "Combining Diacritical Marks"), (0x370, 0x3FF, "Greek (Latin-use letters)"),
                       (0x1D00, 0x1DBF, "Phonetic Extensions"), (0x1DC0, 0x1DFF, "Combining Marks Supplement"), (0x1E00, 0x1EFF, "Latin Extended Additional"),
                       (0x2000, 0x206F, "General Punctuation"), (0x2070, 0x209F, "Superscripts and Subscripts"), (0x20A0, 0x20CF, "Currency Symbols"),
                       (0x2100, 0x214F, "Letterlike Symbols"), (0x2150, 0x218F, "Number Forms"), (0x2190, 0x21FF, "Arrows"), (0x2200, 0x22FF, "Mathematical Operators"),
                       (0x2460, 0x24FF, "Enclosed Alphanumerics"), (0x25A0, 0x25FF, "Geometric Shapes"), (0x27E0, 0x27EF, "Mathematical Brackets"),
                       (0x2C60, 0x2C7F, "Latin Extended-C"), (0xA720, 0xA7FF, "Latin Extended-D"), (0xAB30, 0xAB6F, "Latin Extended-E")):
        if lo <= c <= hi: return nm
    return "Other"
for c in new: blocks[block(c)].append(c)
for k, v in sorted(blocks.items(), key=lambda kv: kv[1][0]):
    lines.append(f"* **{k}** ({len(v)}): " + " ".join(chr(c) if unicodedata.category(chr(c))[0] != "M" else "\u25cc" + chr(c) for c in v))
open(os.path.join(ROOT, "documentation", "latin-coverage-table.md"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
