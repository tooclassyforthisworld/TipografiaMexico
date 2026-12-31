#!/usr/bin/env python3
"""Validation of the extended Latin coverage in the compiled variable font.

  python3 scripts/test_latin_coverage.py [path/to/Mexico[wdth,wght].ttf]

1. coverage of every Google Fonts Latin glyph set (the only gaps allowed are the documented, unsupported ones);
2. test words per language, typed precomposed and decomposed: no .notdef, and the decomposed spelling must render
   (almost) the same outlines as the precomposed one;
3. the OS/2 clip box contains every encoded glyph at the corner instances;
4. interpolation sanity at intermediate instances (area and advance stay inside the corner range).
"""
import sys, os, io, json, unicodedata
import uharfbuzz as hb
import pathops
import glyphsets
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

HERE = os.path.dirname(os.path.abspath(__file__))
VF = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "fonts", "variable", "Mexico[wdth,wght].ttf")

# characters of the GF sets that need drawings the family does not contain (see documentation/latin-coverage.md)
UNSUPPORTED = {0x20AA: "new sheqel (Hebrew letters)", 0x20B9: "Indian rupee (Devanagari ra + bars)",
               0x20BC: "manat (M with a double stem)", 0x20BE: "lari (Georgian letter)", 0x212E: "estimated symbol (glyph exists in two masters only)",
               0x1DBF: "modifier small theta (no theta)", 0x264: "rams horn", 0x1DB6: "modifier small u bar",
               0xA7B2: "J with crossed tail", 0xA7B4: "Latin beta", 0xA7B5: "Latin beta", 0xA7B6: "Latin omega", 0xA7B7: "Latin omega",
               0xA7CB: "rams horn (capital)"}
SETS = ["GF_Latin_Kernel", "GF_Latin_Core", "GF_Latin_Plus", "GF_Latin_Beyond", "GF_Latin_Vietnamese",
        "GF_Latin_African", "GF_Latin_PriAfrican"]
WORDS = {
    "Vietnamese": "Việt Nam Tiếng Việt Nguyễn Trường Đồng Thượng Ổ Ớ Ự ỳ ỷ ỹ ỵ",
    "Yoruba": "Ẹ̀gbẹ́ Ọ̀ṣun ṣe ọmọ Ìbàdàn Ọ̀yọ́ Ẹ́dó",
    "Igbo": "Ụlọ ọkụ ṅ Ị̀gbò Ọ̀nụ́ṅụ́",
    "Hausa": "Ƙasa ɗan Ɓarawo ƙwallo Ɗaya",
    "Twi/Ewe": "Ɛ ɔ Ɔdɔ Ɖe ɖe Ŋ ŋ Ɣ ɣ Ʋ ʋ Fɔ̃",
    "Akan": "Ɛyɛ Ɔman Ɔkɔ",
    "Turkish": "İstanbul ığdır Şişli Ğ ğ Çiçek Öğretmen Ü ü",
    "Romanian": "Ștefan Țara ș ț Ăă Îî Ââ",
    "Polish": "Łódź zażółć gęślą jaźń Ąą Ęę Śś Ćć Żż",
    "Czech/Slovak": "Příliš žluťoučký kůň Ľubľa ďaťčšž Ňň Ř ř Ĺĺ Ŕŕ",
    "Hungarian": "Őrült Űrhajó őű",
    "Nordic": "Ångström Æble Øl þórr Ðorðar ð Þ",
    "Spanish/Catalan": "Ñandú Güell Aguascalientes ç Ç Ŀ l·l ŀ",
    "Asturian": "Ḷḷuna Ḥ ḥ Ñ ñ ḷḷ Ḷ Ḥ",
    "German": "Straße STRAẞE Größe Äpfel Öl Über ẞ",
    "Maltese": "Ħamrun ħ Ċ ċ Ġ ġ Ż ż",
    "Welsh": "Ŵ ŵ Ŷ ŷ Ẁ ẁ Ẃ ẃ Ỳ ỳ",
    "Sami/Finno-Ugric": "Đ đ Ŋ ŋ Ŧ ŧ Č č Š š Ž ž Ǧ ǧ Ǩ ǩ Ǯ ǯ Ʒ ʒ",
    "Navajo": "Ą́ ą́ Ǫ ǫ Ł ł Ǫ́ ǫ́",
}
fail = []
def check(ok, msg):
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok: fail.append(msg)


def instance_bytes(w, wd):
    f = TTFont(VF); instancer.instantiateVariableFont(f, {"wght": w, "wdth": wd}, inplace=True)
    b = io.BytesIO(); f.save(b); return b.getvalue()


def shape(font, text):
    buf = hb.Buffer(); buf.add_str(text); buf.guess_segment_properties()
    hb.shape(font, buf, {"kern": True, "liga": True, "ccmp": True, "mark": True, "mkmk": True})
    return buf


def ink(tt, gs, font, text):
    """Union of the shaped outlines of `text`: (area, bbox, advance)."""
    buf = shape(font, text); order = tt.getGlyphOrder(); x = 0; path = pathops.Path()
    from fontTools.pens.transformPen import TransformPen
    for i, p in zip(buf.glyph_infos, buf.glyph_positions):
        pen = TransformPen(path.getPen(glyphSet=gs), (1, 0, 0, 1, x + p.x_offset, p.y_offset))
        gs[order[i.codepoint]].draw(pen); x += p.x_advance
    path.simplify(fix_winding=True)
    return abs(path.area), path.bounds, x, [order[i.codepoint] for i in buf.glyph_infos]


# ------------------------------------------------------------------------------------------------ 1. coverage
cm = set(TTFont(VF).getBestCmap())
print(f"{len(cm)} encoded code points")
for n in SETS:
    cps = glyphsets.unicodes_per_glyphset(n)
    miss = [c for c in cps if c not in cm]
    unexpected = [c for c in miss if c not in UNSUPPORTED]
    check(not unexpected, f"{n}: {len(cps) - len(miss)}/{len(cps)} ({100 * (len(cps) - len(miss)) / len(cps):.1f}%)"
          + (" unexpected gaps: " + " ".join(f"U+{c:04X}" for c in unexpected) if unexpected else ""))

# ------------------------------------------------------------------------------------------------ 2. words
for w, wd in ((400, 100), (700, 100), (400, 90.8), (700, 109.1)):
    data = instance_bytes(w, wd); tt = TTFont(io.BytesIO(data)); gs = tt.getGlyphSet()
    font = hb.Font(hb.Face(data)); notdef = []; diffs = []
    for lang, text in WORDS.items():
        for word in text.split():
            pre = unicodedata.normalize("NFC", word); dec = unicodedata.normalize("NFD", word)
            a1, b1, adv1, g1 = ink(tt, gs, font, pre)
            if 0 in [font.get_nominal_glyph(ord(ch)) or 0 for ch in pre] or ".notdef" in g1: notdef.append((lang, word))
            a2, b2, adv2, g2 = ink(tt, gs, font, dec)
            if ".notdef" in g2: notdef.append((lang, "decomposed " + word))
            if pre != dec and a1 and a2:
                same = abs(a1 - a2) / a1 < 0.12 and all(abs(p - q) < 40 for p, q in zip(b1, b2)) and abs(adv1 - adv2) < 6
                if not same: diffs.append((word, round(100 * (a2 - a1) / a1, 1), [round(p - q) for p, q in zip(b1, b2)], adv1 - adv2))
    check(not notdef, f"wght {w} wdth {wd}: no .notdef in test words" + (f" {notdef[:6]}" if notdef else ""))
    check(len(diffs) <= 6, f"wght {w} wdth {wd}: decomposed text renders like precomposed ({len(diffs)} words differ)")
    for d in diffs[:12]: print("   differs:", d)

# ------------------------------------------------------------------------------------------------ 3. clip box
base = TTFont(VF); os2 = base["OS/2"]; enc = set(base.getBestCmap().values())
top = bot = 0
for w, wd in ((400, 90.8), (400, 109.1), (700, 90.8), (700, 109.1)):
    inst = instancer.instantiateVariableFont(TTFont(VF), {"wght": w, "wdth": wd}); gs = inst.getGlyphSet()
    for n in enc:
        if n.startswith("arrowD"): continue
        p = pathops.Path(); gs[n].draw(p.getPen(glyphSet=gs))
        if p.bounds: top = max(top, p.bounds[3]); bot = min(bot, p.bounds[1])
check(os2.usWinAscent >= top and os2.usWinDescent >= -bot, f"OS/2 clip box {os2.usWinAscent}/{os2.usWinDescent} contains glyph extremes {top:.0f}/{-bot:.0f}")

# ------------------------------------------------------------------------------------------------ 4. interpolation
def stats(w, wd):
    inst = instancer.instantiateVariableFont(TTFont(VF), {"wght": w, "wdth": wd}); gs = inst.getGlyphSet(); r = {}
    for n in inst.getGlyphOrder():
        p = pathops.Path(); gs[n].draw(p.getPen(glyphSet=gs)); p.simplify(fix_winding=True); r[n] = (abs(p.area), gs[n].width)
    return r
corner = [stats(w, wd) for w in (400, 700) for wd in (90.8, 109.1)]
bad = []
for w, wd in ((550, 100), (475, 95), (650, 104)):
    m = stats(w, wd)
    for n, (a, adv) in m.items():
        if n.startswith("arrowD") or not a: continue
        ca = [c[n][0] for c in corner]; cw = [c[n][1] for c in corner]
        if not (0.85 * min(ca) <= a <= 1.15 * max(ca)) or not (min(cw) - 2 <= adv <= max(cw) + 2): bad.append((n, w, wd))
check(not bad, f"intermediate instances stay inside the corner range ({len(bad)} outliers {bad[:5]})")

print("\nALL CHECKS PASSED" if not fail else f"\n{len(fail)} CHECK(S) FAILED")
sys.exit(1 if fail else 0)
