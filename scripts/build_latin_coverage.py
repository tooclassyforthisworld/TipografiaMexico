#!/usr/bin/env python3
"""Extend Latin coverage of all ten UFO masters (idempotent: glyphs made here are tracked in lib
org.tipografiamexico.generated and rebuilt from scratch on every run).

    python3 scripts/build_latin_coverage.py sources

Phases: Regular drawings of the Bold-only glyphs (ß þ π) -> drawn letters (turned, reversed, barred, hooked, serifed ...)
-> anchors on every base letter -> horn letters -> symbols (arrows from arrow1-6, sup/sub digits, fractions, modifier
letters, shapes, currency) -> combining marks (incl. Vietnamese stacks) -> precomposed letters as components ->
features (ccmp stacking, dotless i / j, numr / dnom / sups / subs / sinf) -> glyph order."""
import math, sys, os, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lc_engine import *
import lc_letters as L, lc_marks as MK, lc_symbols as SY, lc_bold_only as BO
from lc_letters import Ctx, gname

LANG_RANGES = [(0x00C0, 0x024F), (0x1E00, 0x1EFF), (0x2C60, 0x2C7F), (0xA720, 0xA7FF)]


def target_cps():
    import glyphsets
    t = set()
    for s in ("GF_Latin_Kernel", "GF_Latin_Core", "GF_Latin_Plus", "GF_Latin_Beyond", "GF_Latin_Vietnamese",
              "GF_Latin_African", "GF_Latin_PriAfrican"):
        t |= set(glyphsets.unicodes_per_glyphset(s))
    for a, b in LANG_RANGES: t |= set(range(a, b + 1))
    return sorted(t)


def purge(font):
    for n in list(registry(font)):
        if n in font: del font[n]
    font.lib[GEN_KEY] = []
    for gr, members in font.groups.items():
        members[:] = [m for m in members if m in font]
    order = font.lib.get("public.glyphOrder")
    if order is not None: font.lib["public.glyphOrder"] = [n for n in order if n in font]


def cmap_of(font):
    m = {}
    for g in font:
        for u in g.unicodes: m.setdefault(u, g.name)
    return m


def base_letter_names(font):
    names = []
    for g in font:
        if not g.unicodes or not g.contours or g.components: continue
        cp = g.unicodes[0]
        if unicodedata.category(chr(cp)) not in ("Lu", "Ll"): continue
        if len(unicodedata.normalize("NFD", chr(cp))) > 1: continue
        names.append(g.name)
    return names


def anchors_missing_only(c, names):
    f = c.f; M = c.M
    def b_(n): return f[n].getBounds(f)
    gapU = b_("acute")[1] + (b_("Aacute")[3] - b_("acute")[3]) - b_("A")[3]
    gapL = b_("acute")[1] + (b_("aacute")[3] - b_("acute")[3]) - b_("a")[3]
    for name in names:
        g = f[name]
        have = {a.name for a in g.anchors}
        ch = chr(g.unicodes[0]); upper = ch.isupper()
        x0, y0, x1, y1 = b_(name); gap = gapU if upper else gapL; xc = (x0 + x1) / 2
        if name == "dotlessi" or name.endswith(".dotless"): pass
        want = {"top": (xc, y1 + gap), "bottom": (xc, y0 - MK.GAP_BELOW),
                "ogonek": (x1 - 0.12 * (x1 - x0), min(y0, 0)), "horn": (x1 - 0.30 * M.stem, y1 - 0.9 * M.stem)}
        for k, (ax, ay) in want.items():
            if k not in have: g.anchors.append(Anchor(round(float(ax)), round(float(ay)), name=k))


def features_text(f):
    above = ["gravecomb", "acutecomb", "uni0302", "tildecomb", "uni0304", "uni0306", "dotaccentcomb", "dieresiscomb",
             "uni030A", "hungarumlautcomb", "uni030C"] + [MK.mname(cp) for cp, (n, k) in MK.NEW_MARKS.items() if k == "above"] + \
            list(MK.STACK.values())
    below = ["dotbelowcomb", "uni0324", "uni0325", "uni032C", "uni032D", "uni032E", "uni0330", "uni0331", "uni0327", "uni0328"] + \
            [MK.mname(cp) for cp, (n, k) in MK.NEW_MARKS.items() if k == "below"]
    above = [n for n in above if n in f]; below = [n for n in below if n in f]
    stack = "\n".join(f"    sub {MK.mname(lo)} {MK.mname(up)} by {nm};" for (lo, up), nm in MK.STACK.items() if nm in f)
    digs = SY.DIGITS
    sup = [gname(SY.SUP_CP[i]) for i in range(10)]; sub = [gname(SY.SUB_CP[i]) for i in range(10)]
    dn = [d + ".dnom" for d in digs]
    j0 = gname(0x237)
    return f"""languagesystem DFLT dflt;
languagesystem latn dflt;

@MarkAbove = [{' '.join(above)}];
@MarkBelow = [{' '.join(below)}];

lookup ccmp_stack {{
    # Vietnamese: circumflex / breve with grave, acute, hook above, tilde get their own staggered arrangement
{stack}
}} ccmp_stack;

lookup ccmp_dotless {{
    # an i / j carrying a mark above loses its dot (otherwise the mark would sit on top of the dot)
    sub i' @MarkAbove by dotlessi;
    sub i' @MarkBelow @MarkAbove by dotlessi;
    sub j' @MarkAbove by {j0};
    sub j' @MarkBelow @MarkAbove by {j0};
    sub istroke' @MarkAbove by istroke.dotless;
    sub istroke' @MarkBelow @MarkAbove by istroke.dotless;
}} ccmp_dotless;

feature ccmp {{
    lookup ccmp_stack;
    lookup ccmp_dotless;
}} ccmp;

feature liga {{
    sub f l by fl;
    sub f i by fi;
}} liga;

feature numr {{ sub [{' '.join(digs)}] by [{' '.join(sup)}]; }} numr;
feature dnom {{ sub [{' '.join(digs)}] by [{' '.join(dn)}]; }} dnom;
feature sups {{ sub [{' '.join(digs)}] by [{' '.join(sup)}]; }} sups;
feature subs {{ sub [{' '.join(digs)}] by [{' '.join(sub)}]; }} subs;
feature sinf {{ sub [{' '.join(digs)}] by [{' '.join(sub)}]; }} sinf;
"""


def run(src):
    masters = open_masters(src)
    ok_set = set(target_cps())
    # 0. clean
    for f in masters.values(): purge(f)
    # 1. Regular drawings of the glyphs only the Bold series had
    BO.lighten(masters)
    report = {}
    for name, f in masters.items():
        c = Ctx(f)
        for batch in (L.batch_turned, L.batch_bars, L.batch_hooks, L.batch_serifed, L.batch_misc, L.batch_ezh, L.batch_sharp_s, L.batch_ldot):
            batch(c)
        anchors_missing_only(c, base_letter_names(f))
        MK.horn_letters(c); MK.horn_anchors(c)
        SY.digits_small(c); SY.fractions(c); SY.small_letters(c); SY.arrows(c); SY.shapes(c); SY.chevrons(c)
        SY.currency(c); SY.misc(c)
        anchors_missing_only(c, [n for n in base_letter_names(f) if n not in {a for a in []}])
        MK.new_marks(c)
        MK.unify_cedillas(c)
        cm = cmap_of(f); built = []
        for cp in sorted(ok_set):
            if cp in cm: continue
            if unicodedata.category(chr(cp)) not in ("Lu", "Ll", "Lm", "Lo"): continue
            if MK.build_composite(c, cp, cm, gname): built.append(cp)
        MK.cedilla_c(c, cmap_of(f))
        MK.anchor_drawn_composites(c, cmap_of(f))
        MK.optical_j(c, cmap_of(f))
        # skip list: Bold-only glyphs now exist everywhere
        skip = [n for n in f.lib.get("public.skipExportGlyphs", []) if n not in ("germandbls", "pi", "thorn")]
        f.lib["public.skipExportGlyphs"] = skip
        f.features.text = features_text(f)
        order = f.lib.get("public.glyphOrder", [])
        have = set(order)
        newn = [g.name for g in f if g.name not in have]
        f.lib["public.glyphOrder"] = list(order) + sorted(newn, key=lambda n: (f[n].unicodes[0] if f[n].unicodes else 1 << 30, n))
        report[name] = (len(c.made), len(built))
        print(f"{name}: {len(c.made)} glyphs built here, {len(built)} precomposed letters")
    # Windows clipping box: tall stacked-mark capitals (Å + acute, Vietnamese ỔỂ…) and low dot-below descenders must not clip
    top = bottom = 0.0
    for n, f in masters.items():
        for g in f:
            if g.name.startswith("arrowD") or g.name in f.lib.get("public.skipExportGlyphs", []): continue
            b = g.getControlBounds(f)
            if b: top = max(top, b[3]); bottom = min(bottom, b[1])
    win_a, win_d = int(math.ceil(top / 10.0) * 10 + 10), int(math.ceil(-bottom / 10.0) * 10 + 10)
    print(f"usWinAscent {win_a}  usWinDescent {win_d}")
    for n, f in masters.items():
        f.info.openTypeOS2WinAscent = max(win_a, f.info.openTypeOS2WinAscent or 0)
        f.info.openTypeOS2WinDescent = max(win_d, f.info.openTypeOS2WinDescent or 0)
    for n, f in masters.items():
        for g in f:
            g.width = float(g.width) if g.width != int(g.width) else int(g.width)
            for comp in g.components:
                comp.transformation = tuple(float(v) for v in comp.transformation)
            for a in g.anchors:
                a.x = round(float(a.x)); a.y = round(float(a.y))
        f.save(os.path.join(src, f"Mexico-{n}.ufo"), overwrite=True)


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "sources")
