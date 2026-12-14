"""Compose accented letters from the pieces of a lettering drawn as columns of ink.

Each glyph is a float or uint8 array with the full height of its lettering, so rows
are shared by every letter. A mark is the ink above the body of a donor letter; it
moves to another letter with the same offset from the centre of the body. As in a
font with combining marks, the composed letter keeps the advance of its base.
"""
import unicodedata

import cv2
import numpy as np

# Spanish letters, each composed from a base letter and a donor with the same mark.
ACUTE = {"Á": "A", "É": "E", "Í": "I", "Ó": "O", "Ú": "U",
         "á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u"}
GRAVE = {"À": "Á", "È": "É", "à": "á", "è": "é"}
DIAERESIS = {"Ü": "U", "ü": "u"}


def base_letter(ch):
    """The letter that sets the spacing of a composed letter: Á is spaced as A."""
    return unicodedata.normalize("NFD", ch)[0]


def _parts(glyph, level):
    count, labels, stats, _ = cv2.connectedComponentsWithStats((glyph > level).astype(np.uint8))
    return labels, [(i, *stats[i]) for i in range(1, count)]


def split_mark(glyph, level):
    """Return (body, mark, body box) where the mark is the ink entirely above the body."""
    labels, parts = _parts(glyph, level)
    main = max(parts, key=lambda p: p[5])
    top = main[2]
    above = [p for p in parts if p[2] + p[4] <= top + 1 and p[0] != main[0]]
    if not above:
        raise ValueError("The donor letter has no mark above its body")
    region = np.isin(labels, [p[0] for p in above]).astype(np.uint8)
    region = cv2.dilate(region, np.ones((5, 5), np.uint8))
    region[top:] = 0
    mark = glyph * region
    body = glyph - mark
    return body, mark, (main[1], main[2], main[3], main[4])


def _centre(glyph, level):
    xs = np.flatnonzero((glyph > level).any(axis=0))
    return (xs.min() + xs.max() + 1) / 2


def _ink_top(glyph, level):
    return int(np.flatnonzero((glyph > level).any(axis=1)).min())


def place_mark(base, mark, dx, level, dy=0):
    """Draw a mark over a base letter, dx pixels right of its centre and dy rows lower."""
    result = base.copy()
    xs = np.flatnonzero((mark > level).any(axis=0))
    shift = int(round(_centre(base, level) + dx - (xs.min() + xs.max() + 1) / 2))
    rows = np.flatnonzero((mark > 0).any(axis=1))
    for y in rows:
        if 0 <= y + dy < result.shape[0]:
            for x in np.flatnonzero(mark[y] > 0):
                if 0 <= x + shift < result.shape[1]:
                    result[y + dy, x + shift] = max(result[y + dy, x + shift], mark[y, x])
    return result


def transfer_mark(base, donor, level, mirror=False, scale=1.0):
    """Copy the mark of a donor to a base letter, keeping its offset from the body.

    A base letter taller or shorter than the body of the donor moves the mark with its
    top. Mirroring turns a grave accent into an acute one; scale sizes it for capitals.
    """
    _, mark, (x, top, w, _) = split_mark(donor, level)
    dx = _centre(mark, level) - (x + w / 2)
    if mirror:
        mark = np.fliplr(mark)
        dx = -dx
    if scale != 1:
        ys = np.flatnonzero((mark > 0).any(axis=1))
        bottom = ys.max() + 1
        size = (mark.shape[1], int(round(bottom * scale)))
        enlarged = cv2.resize(mark[:bottom].astype(np.float32), size, interpolation=cv2.INTER_CUBIC)
        gap = top - bottom
        mark = np.zeros_like(mark, dtype=np.float32)
        end = top - int(round(gap * scale))
        rows = min(end, enlarged.shape[0])
        mark[end - rows:end] = enlarged[enlarged.shape[0] - rows:]
        mark = np.clip(mark, 0, 255 if base.dtype == np.uint8 else 1).astype(base.dtype)
        dx *= scale
    return place_mark(base, mark, dx, level, _ink_top(base, level) - top)


def tilde_mark(shape, centre_x, centre_y, width, stroke, depth, level=.5, samples=8):
    """Draw a wave with the stroke weight of the lettering, thicker in the middle of each bow."""
    h, w = shape
    canvas = np.zeros((h * samples, w * samples), np.uint8)
    t = np.linspace(0, 1, 97)
    wave = depth / 2 * np.sin(2 * np.pi * t)
    weight = stroke / 2 * (.65 + .35 * np.sin(np.pi * t))
    xs = centre_x - width / 2 + width * t
    top = np.column_stack((xs, centre_y - wave - weight))
    bottom = np.column_stack((xs, centre_y - wave + weight))
    polygon = np.round(np.vstack((top, bottom[::-1])) * samples).astype(np.int32)
    cv2.fillPoly(canvas, [polygon], 255)
    mark = cv2.resize(canvas, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    return mark if level <= 1 else mark * 255


def add_tilde(base, level, gap, stroke, width=None, depth=None):
    """Return Ñ or ñ: a wave over the base letter, gap pixels above its top."""
    ys, xs = np.nonzero(base > level)
    span = xs.max() + 1 - xs.min()
    width = .78 * span if width is None else width
    depth = max(stroke * 1.1, .14 * width) if depth is None else depth
    centre_y = ys.min() - gap - (depth + stroke) / 2
    scale = 255 if base.dtype == np.uint8 else 1
    mark = tilde_mark(base.shape, (xs.min() + xs.max() + 1) / 2, centre_y, width, stroke, depth,
                      level=1 if scale == 1 else 2)
    out = np.maximum(base.astype(np.float32), mark)
    return np.rint(out).astype(np.uint8) if base.dtype == np.uint8 else out


def add_diaeresis(base, level, gap, diameter, spacing):
    """Return Ü or ü: two round dots over the base letter, gap pixels above its top."""
    ys, xs = np.nonzero(base > level)
    samples = 8
    h, w = base.shape
    canvas = np.zeros((h * samples, w * samples), np.uint8)
    cx, cy = (xs.min() + xs.max() + 1) / 2, ys.min() - gap - diameter / 2
    for side in (-1, 1):
        centre = (int(round((cx + side * spacing / 2) * samples)), int(round(cy * samples)))
        cv2.circle(canvas, centre, int(round(diameter / 2 * samples)), 255, -1)
    mark = cv2.resize(canvas, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)
    scale = 1 if base.dtype == np.uint8 else 1 / 255
    out = np.maximum(base.astype(np.float32), mark * scale)
    return np.rint(out).astype(np.uint8) if base.dtype == np.uint8 else out


def rescale(glyph, level, height, widen=1.0):
    """Scale a letter to another body height on the same baseline, keeping the canvas height."""
    ys, _ = np.nonzero(glyph > level)
    top, base = ys.min(), ys.max() + 1
    scale = height / (base - top)
    w = max(1, int(round(glyph.shape[1] * scale * widen)))
    h = int(round(base * scale))
    resized = cv2.resize(glyph[:base].astype(np.float32), (w, h),
                         interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC)
    out = np.zeros((glyph.shape[0], w), np.float32)
    if h <= base:
        out[base - h:base] = resized
    else:
        out[:base] = resized[h - base:]
    out = np.clip(out, 0, 255 if glyph.dtype == np.uint8 else 1)
    return np.rint(out).astype(np.uint8) if glyph.dtype == np.uint8 else out
