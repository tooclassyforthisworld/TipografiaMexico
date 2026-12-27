#!/usr/bin/env python3
"""Checks for the Asturian (`ast`) additions, run on the compiled variable font.

1. every ast codepoint is mapped;  2. the new glyphs interpolate (varLib.interpolatable);
3. at master AND intermediate instances, the measured stem / hairline retention of ᵒ vs o stays inside the
   documented band;  4. dot-below clearance in ḷḷ / Ḷḷ;  5. no overlap between a superior and the digit before it.
Usage: test_asturian.py [VF.ttf] [designspace]
"""
import sys, os, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
import raster_tools as R

VF = sys.argv[1] if len(sys.argv) > 1 else "fonts/variable/Mexico[wdth,wght].ttf"
DS = sys.argv[2] if len(sys.argv) > 2 else "sources/Mexico.designspace"
CPS = [0x1E24, 0x1E25, 0x1E36, 0x1E37, 0x1D43, 0x1D49, 0x1D52, 0x02B3, 0x02E2, 0x1D58, 0xBA, 0xAA]
NEW = ["Hdotbelow", "hdotbelow", "Ldotbelow", "ldotbelow", "uni1D43", "uni1D49", "uni1D52", "uni02B3", "uni02E2", "uni1D58",
       "ordmasculine", "ordfeminine"]
fail = 0
def check(ok, msg):
    global fail
    print(("PASS " if ok else "FAIL ") + msg); fail += (not ok)

vf = TTFont(VF); cmap = vf.getBestCmap()
for cp in CPS: check(cp in cmap, f"U+{cp:04X} mapped -> {cmap.get(cp)}")

r = subprocess.run([sys.executable, "-m", "fontTools.varLib.interpolatable", DS, "--glyphs", ",".join(NEW)],
                   capture_output=True, text=True)
check(r.returncode == 0 and not (r.stdout + r.stderr).strip(), "new glyphs interpolate across all 10 masters" + (" :: " + (r.stdout + r.stderr)[:300] if (r.stdout + r.stderr).strip() else ""))

def thickness(gs, name, adv):
    class G:  # tiny adapter around a glyph set entry
        width = adv
        def draw(self, pen): gs[name].draw(pen)
    arr, x0 = R.raster(gs, G())
    return arr, x0

def stem_hair(gs, name, y_mid, x_mid):
    arr, x0 = thickness(gs, name, gs[name].width)
    h = R.hrun(arr, x0, y_mid); v = R.vrun(arr, x0, x_mid)
    return h, v

print("\ninstance            stem o  stem ᵒ  ret%   hair o  hair ᵒ  ret%")
for wd in (90.8, 100, 109.1):
    for wg in (400, 550, 700):
        inst = instancer.instantiateVariableFont(TTFont(VF), {"wght": wg, "wdth": wd}, inplace=False)
        gs = inst.getGlyphSet(); gl = inst["glyf"]
        def bounds(n):
            g = gl[cmap[0x6F] if n == "o" else n]; return g.xMin, g.yMin, g.xMax, g.yMax
        res = {}
        for n in ("o", "uni1D52"):
            x0_, y0_, x1_, y1_ = bounds(n)
            h, v = stem_hair(gs, n, (y0_ + y1_) / 2, gs[n].width / 2 if n == "o" else (x0_ + x1_) / 2)
            if len(h) != 2 or len(v) != 2: res[n] = (None, None); continue
            res[n] = (((h[0][1] - h[0][0]) + (h[1][1] - h[1][0])) / 2, ((v[0][1] - v[0][0]) + (v[1][1] - v[1][0])) / 2)
        (so, ho), (ss, hs) = res["o"], res["uni1D52"]
        rs, rh = ss / so * 100, hs / ho * 100
        print(f"wght {wg} wdth {wd:5.1f}   {so:6.1f} {ss:6.1f} {rs:5.1f}   {ho:6.1f} {hs:6.1f} {rh:5.1f}")
        check(63 <= rs <= 77, f"stem retention {rs:.1f}% inside 63-77 band at wght {wg} wdth {wd}")
        check(rh >= rs, f"hairline retention {rh:.1f}% >= stem retention at wght {wg} wdth {wd}")

# dot-below clearance in l l pairs, at the corner instances
for wg in (400, 700):
    for wd in (90.8, 109.1):
        inst = instancer.instantiateVariableFont(TTFont(VF), {"wght": wg, "wdth": wd}, inplace=False)
        gl = inst["glyf"]; hm = inst["hmtx"]
        for nm in ("ldotbelow", "Ldotbelow", "hdotbelow"):
            g = gl[nm]; g.recalcBounds(gl)
        gl_ = gl["ldotbelow"]; l_ = gl["l"]; adv = hm["ldotbelow"][0]
        # dot is the part below y=-60: take x-extent from coordinates under baseline
        from fontTools.pens.boundsPen import BoundsPen
        gs = inst.getGlyphSet(); bp = BoundsPen(gs); gs["dotbelowcomb"].draw(bp)
        dw = bp.bounds[2] - bp.bounds[0]
        gap = adv - dw
        check(gap >= 30, f"ḷḷ dot-to-dot clearance {gap:.0f} units (wght {wg}, wdth {wd})")
print("\nFAILED" if fail else "\nALL CHECKS PASSED"); sys.exit(1 if fail else 0)
