#!/usr/bin/env python3
"""Centre the two dots of the hand-drawn dieresis letters (ä ë ï ö ü Ä Ï Ö Ü) over their base letter (ÿ Ÿ Ë keep their drawn placement).

In the original masters the dieresis was drawn per letter and drifted: in the Regular masters the dots of ä and ü sit 7-13 units
left of the letter's centre line, in the Bold masters ä sits up to 9.5 units right.  The rule is the one the anchor system
uses for every other accent: the midpoint between the two dots lies on the horizontal centre of the letter body as drawn in the same glyph (the base letter's `top` anchor x).
Both dots move by the same amount, so shape, size and spacing of the dots are untouched.
Usage: fix_dieresis_centering.py SOURCES_DIR
"""
import sys, os
import ufoLib2

NAMES = ["Serie1", "Serie1.5", "Serie2", "Serie2.5", "Serie3", "Serie4PA", "Serie4PB", "Serie4PC", "Serie4PD", "Serie4PE"]
# y Y E are left as drawn: their optical centre is not the bounding-box centre (arms of y, stem of E)
GLYPHS = {"adieresis": "a", "edieresis": "e", "idieresis": "dotlessi", "odieresis": "o", "udieresis": "u",
          "Adieresis": "A", "Idieresis": "I", "Odieresis": "O", "Udieresis": "U"}


def bbox(c):
    xs = [p.x for p in c.points]; ys = [p.y for p in c.points]
    return min(xs), min(ys), max(xs), max(ys)


def dots_of(font, g, base):
    top = font[base].getBounds(font)[3]
    out = []
    for c in g.contours:
        x0, y0, x1, y1 = bbox(c)
        if x1 - x0 < 170 and y1 - y0 < 170 and y0 > top - 10 and len(c.points) == 12: out.append(c)
    return out


def main(src):
    for n in NAMES:
        path = os.path.join(src, f"Mexico-{n}.ufo"); f = ufoLib2.Font.open(path); log = []
        for name, base in GLYPHS.items():
            if name not in f or f[name].components: continue
            g = f[name]; dots = dots_of(f, g, base)
            if len(dots) != 2: log.append(f"{name}:skip({len(dots)})"); continue
            body = [c for c in g.contours if c not in dots]               # the letter itself, as drawn in this glyph
            bb = [bbox(c) for c in body]
            target = (min(b[0] for b in bb) + max(b[2] for b in bb)) / 2
            bs = sorted(bbox(c) for c in dots)
            mid = (bs[0][0] + bs[0][2] + bs[1][0] + bs[1][2]) / 4
            shift = round(target - mid)
            if abs(shift) < 1: continue
            for c in dots:
                for p in c.points: p.x += shift
            log.append(f"{name}:{shift:+d}")
        f.save(path, overwrite=True); print(f"{n:9s}", " ".join(log))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "sources")
