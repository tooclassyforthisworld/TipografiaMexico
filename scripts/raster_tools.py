#!/usr/bin/env python3
"""Small raster helpers used to *measure* a master's design (stems, hairlines, counters, spacing).

Outlines are flattened and filled with the even-odd rule at SCALE px per font unit, so every measurement
is made on the real shape instead of on guessed constants.  Used by build_asturian.py.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageChops
from fontTools.pens.basePen import BasePen

SCALE = 2          # pixels per font unit
PAD = 200          # units of padding around the origin box
H_TOP, H_BOT = 1000, -300


class _Flat(BasePen):
    def __init__(self, gs, steps=24):
        super().__init__(gs); self.contours = []; self.cur = None; self.steps = steps
    def _moveTo(self, p): self.cur = [p]
    def _lineTo(self, p): self.cur.append(p)
    def _curveToOne(self, p1, p2, p3):
        p0 = self.cur[-1]
        for i in range(1, self.steps + 1):
            t = i / self.steps; u = 1 - t
            self.cur.append((u**3*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t**3*p3[0],
                             u**3*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t**3*p3[1]))
    def _qCurveToOne(self, p1, p2):
        p0 = self.cur[-1]
        for i in range(1, self.steps + 1):
            t = i / self.steps; u = 1 - t
            self.cur.append((u*u*p0[0] + 2*u*t*p1[0] + t*t*p2[0], u*u*p0[1] + 2*u*t*p1[1] + t*t*p2[1]))
    def _closePath(self): self.contours.append(self.cur); self.cur = None
    def _endPath(self): self.contours.append(self.cur); self.cur = None


def flat_contours(font, glyph):
    pen = _Flat(font)
    glyph.draw(pen)
    return pen.contours


def raster(font, glyph, x0=-PAD, width=None):
    """Return boolean array a[y_row, x_col] (row 0 = H_TOP) and the x origin used."""
    width = width if width is not None else glyph.width
    W = int((width + 2 * PAD) * SCALE); H = int((H_TOP - H_BOT) * SCALE)
    acc = Image.new("1", (W, H), 0)
    for c in flat_contours(font, glyph):
        im = Image.new("1", (W, H), 0)
        ImageDraw.Draw(im).polygon([((x - x0) * SCALE, (H_TOP - y) * SCALE) for x, y in c], fill=1)
        acc = ImageChops.logical_xor(acc, im)
    return np.array(acc, dtype=bool), x0


def hrun(arr, x0, y, x_from=None):
    """Runs (start,end) in font units of ink along the horizontal line at height y."""
    row = arr[int((H_TOP - y) * SCALE)]
    return _runs(row, lambda i: i / SCALE + x0)


def vrun(arr, x0, x):
    col = arr[:, int((x - x0) * SCALE)]
    return _runs(col, lambda i: H_TOP - i / SCALE)


def _runs(line, conv):
    d = np.diff(np.concatenate([[0], line.astype(np.int8), [0]]))
    s = np.where(d == 1)[0]; e = np.where(d == -1)[0]
    return [tuple(sorted((conv(a), conv(b)))) for a, b in zip(s, e)]


def ink_profile(arr, x0, y_lo, y_hi):
    """Left/right extent of ink per row between y_lo..y_hi (font units)."""
    rows = range(int((H_TOP - y_hi) * SCALE), int((H_TOP - y_lo) * SCALE))
    left, right = [], []
    for r in rows:
        xs = np.where(arr[r])[0]
        left.append(xs[0] / SCALE + x0 if len(xs) else None)
        right.append(xs[-1] / SCALE + x0 if len(xs) else None)
    return left, right
