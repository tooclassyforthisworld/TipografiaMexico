#!/usr/bin/env python3
"""Per-master optical compensation for the Asturian superior letters (*lletres volaes*).

A superior letter must NOT be a uniformly scaled lowercase: at ~60 % size every stroke becomes too light, the
counters clog and the contrast reads wrong.  This module

  1. MEASURES each master (vertical stem S, horizontal hairline Hh, counters, overshoot) on the real outlines
     of `o`, and
  2. DERIVES, for that master only, the compensation parameters that are then applied by build_asturian.py.

Why per master: the room available to thicken strokes before the counters close is not the same everywhere.
Measured on `o`, the counter/stem ratio goes from 2.5 (Serie4PA, Regular, wide) down to 1.4 (Serie3, Bold,
condensed).  So the retention of stem weight, the hairline gain, the ink-trap depth and the sidebearings are
all functions of the measured master, never one global constant.

Rules (all parameters are in RULES and are written into the font's UFO lib under `org.tipografiamexico.ast`):
  * stem retention r_stem is 65-75 % of the original stem; low-counter masters get the low end
  * hairlines keep a higher share (r_hair > r_stem): contrast is reduced to GAMMA of the original contrast
  * horizontal proportions widen just enough that the counters keep >= RHO of the geometrically scaled counter
  * overshoot is OV_GAIN x the scaled overshoot
  * ink traps open by KAPPA * stem; terminals facing an aperture are pulled back PHI * offset
  * sidebearings: max(LAMBDA * scaled original + offset, SIGMA * stem)
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import raster_tools as R

NAMES = ["Serie1", "Serie1.5", "Serie2", "Serie2.5", "Serie3",
         "Serie4PA", "Serie4PB", "Serie4PC", "Serie4PD", "Serie4PE"]

RULES = dict(
    T_FLAT=316.0,        # flat x-height of the superior letters (units); sits on capHeight, matches the old º/ª band
    R_STEM_MIN=0.65, R_STEM_MAX=0.75,   # allowed stem-retention band (share of the ORIGINAL stem thickness kept)
    Q_LOW=1.4, Q_HIGH=2.5,              # counter/stem ratio that maps to the low / high end of the band
    GAMMA=0.40,          # fraction of the original contrast (S/Hh - 1) that survives
    RHO=1.02,            # counter retention vs the counter of a pure geometric scale
    OV_GAIN=1.30,        # overshoot gain over the scaled overshoot
    KAPPA_MIN=0.08, KAPPA_MAX=0.18,     # ink-trap depth / new stem
    PHI=1.20,            # terminal pull-back / offset applied to that terminal's stroke
    LAMBDA=1.35,         # sidebearing looseness factor on the scaled original
    SIGMA=0.55,          # minimum sidebearing / new stem
    FLAT_TOP=532.0,      # flat x-height of the family (x z v w), measured
    OV0=14.0,            # round overshoot of the family (o: -14 / 546)
)


def measure(font):
    """Stem, hairline and counters of `o` plus the family flat/overshoot lines, in font units."""
    o = font["o"]
    arr, x0 = R.raster(font, o)
    cy = (font["x"].getBounds(font)[3] + 0) / 2
    cx = o.width / 2
    h = R.hrun(arr, x0, 266)
    v = R.vrun(arr, x0, cx)
    assert len(h) == 2 and len(v) == 2, (h, v)
    S = ((h[0][1] - h[0][0]) + (h[1][1] - h[1][0])) / 2
    Hh = ((v[0][1] - v[0][0]) + (v[1][1] - v[1][0])) / 2
    return dict(S=S, Hh=Hh,
                W_o=h[1][1] - h[0][0], H_o=v[0][1] - v[1][0],
                cw=h[1][0] - h[0][1], ch=v[0][0] - v[1][1],
                x_flat=font["x"].getBounds(font)[3])


def derive(m, rules=RULES):
    """Compensation parameters for one master from its measurements `m`."""
    r = rules
    S, Hh = m["S"], m["Hh"]
    q = m["cw"] / S                                   # how much room the counter leaves around the stem
    t = min(1.0, max(0.0, (q - r["Q_LOW"]) / (r["Q_HIGH"] - r["Q_LOW"])))
    r_stem = r["R_STEM_MIN"] + (r["R_STEM_MAX"] - r["R_STEM_MIN"]) * t
    c0 = S / Hh                                       # original contrast
    c1 = 1 + r["GAMMA"] * (c0 - 1)                    # reduced contrast
    r_hair = r_stem * c0 / c1                         # hairlines keep a larger share than stems
    Tf = r["T_FLAT"]; F = r["FLAT_TOP"]
    s_y = (Tf - r_hair * Hh) / (F - Hh)               # flat-to-flat height lands exactly on T_FLAT
    dy = (r_hair - s_y) * Hh / 2                      # normal offset on horizontal strokes (per side)
    # horizontal scale: counters keep RHO x the geometric counter (s_y * original counter)
    S1 = r_stem * S
    cw1 = r["RHO"] * s_y * m["cw"]
    W1 = cw1 + 2 * S1                                 # target ink width of the superior o
    s_x = (W1 - r_stem * S) / (m["W_o"] - S)
    dx = (r_stem - s_x) * S / 2                       # normal offset on vertical strokes (per side)
    ink_h = s_y * m["H_o"] + 2 * dy
    omega = (W1 / ink_h) / (m["W_o"] / m["H_o"])      # widening of the proportions vs the lowercase o
    ov = r["OV_GAIN"] * s_y * r["OV0"]
    ov_extra = ov - s_y * r["OV0"]
    S_new, H_new = r_stem * S, r_hair * Hh
    kappa = min(r["KAPPA_MAX"], max(r["KAPPA_MIN"], r["KAPPA_MIN"] + 0.35 * (S_new / Tf - 0.20)))
    d_mean = (dx + dy) / 2
    return dict(q=q, r_stem=r_stem, r_hair=r_hair, contrast0=c0, contrast1=c1, s_x=s_x, s_y=s_y, dx=dx, dy=dy,
                omega=omega, ov=ov, ov_extra=ov_extra, S_new=S_new, H_new=H_new, kappa=kappa,
                trap=kappa * S_new, pull=r["PHI"] * max(d_mean, 0.0),
                b_y=(718.0 - r["T_FLAT"]) + dy)


def table(sources_dir):
    import ufoLib2
    rows = []
    for n in NAMES:
        f = ufoLib2.Font.open(os.path.join(sources_dir, f"Mexico-{n}.ufo"))
        m = measure(f); d = derive(m)
        rows.append((n, m, d))
    return rows


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else "sources"
    print(f"{'master':9s} {'S':>5s} {'Hh':>5s} {'cw/S':>5s} | {'r_stem':>6s} {'r_hair':>6s} {'s_x':>5s} {'s_y':>5s} "
          f"{'dx':>5s} {'dy':>5s} {'omega':>5s} {'ov':>5s} {'trap':>5s} {'pull':>5s}")
    for n, m, d in table(src):
        print(f"{n:9s} {m['S']:5.1f} {m['Hh']:5.1f} {d['q']:5.2f} | {d['r_stem']*100:5.1f}% {d['r_hair']*100:5.1f}% "
              f"{d['s_x']:5.3f} {d['s_y']:5.3f} {d['dx']:5.1f} {d['dy']:5.1f} {d['omega']:5.3f} {d['ov']:5.1f} "
              f"{d['trap']:5.1f} {d['pull']:5.1f}")
