"""Rebuild glyph outlines and metrics for the two special messages from a benchmark copy."""
import argparse
from pathlib import Path
import runpy

import cv2
import numpy as np
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

from paths import ASSETS, independent_path


ROOT = Path(__file__).resolve().parent
OUTPUT = ASSETS / "fonts" / "event-notices.ttf"
SCALE = 16  # samples per pixel when tracing the 50% coverage contour
UNITS = 64  # outline units per pixel when rendering the font at 32 px
BASELINE = 23


def strips(image, text):
    a = np.asarray(image.convert("RGBA")).astype(float)
    face = (np.clip((a[:, :, 2] - 10) / 197, 0, 1) * a[:, :, 3]).round().astype(np.uint8)
    xs = np.flatnonzero(face.max(axis=0) > 133)
    groups = np.split(xs, np.where(np.diff(xs) > 1)[0] + 1)
    letters = text.replace(" ", "")
    if len(letters) != len(groups):
        raise ValueError(f"Cannot recognise the letter boundaries in {text!r}")
    pieces = []
    for i, (letter, group) in enumerate(zip(letters, groups)):
        x = int(group[0])
        end = int(group[-1]) + 1
        # Exclude coverage from neighbouring letters.
        left = max(x - 2, (int(groups[i - 1][-1]) + 1 + x) // 2 if i else 0)
        right = min(end + 2, (int(groups[i + 1][0]) + end + 1) // 2 if i + 1 < len(groups) else face.shape[1])
        pieces.append((letter, face[:, left:right], left, x))
    return pieces


def outlines(m, width=1.0, height=1.0):
    large = cv2.resize(np.pad(m, ((0, 0), (2, 2))), None, fx=SCALE, fy=SCALE,
                       interpolation=cv2.INTER_CUBIC)
    curves, _ = cv2.findContours((large >= 128).astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    lines = []
    for curve in curves:
        if cv2.contourArea(curve) < SCALE**2 / 3:
            continue
        points = cv2.approxPolyDP(curve, .85, True)[:, 0, :][::-1].astype(float)
        points[:, 0] = ((points[:, 0] + .5) / SCALE - 2) * width
        points[:, 1] = (BASELINE - (points[:, 1] + .5) / SCALE) * height
        lines.append(points)
    edge = min(p[:, 0].min() for p in lines)
    for p in lines:
        p[:, 0] -= edge
    return lines, edge


def _area(curve):
    x, y = curve[:, 0], curve[:, 1]
    return float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) / 2


def _ink(mask):
    columns = np.flatnonzero(mask.max(axis=0) > 133)
    return mask[:, columns[0] - 1:columns[-1] + 2]


def _overlay(left, right, shift):
    width = max(left.shape[1], shift + right.shape[1])
    out = np.zeros((left.shape[0], width), np.uint8)
    out[:, :left.shape[1]] = left
    np.maximum(out[:, shift:shift + right.shape[1]], right, out=out[:, shift:shift + right.shape[1]])
    return out


def composed_masks(masks, stem):
    """Draw J, M, Q, W and X, which no special message shows, from letters of the same design."""
    v, n, u = (_ink(masks[c]) for c in "VNU")
    rows = np.flatnonzero(v.max(axis=1) > 133)
    top, bottom = rows[0], rows[-1]
    # W: two V whose inner arms meet at the cap height.
    w = _overlay(v, v, v.shape[1] - stem - 2)
    # X: two crossed strokes with the cap height, the width of V and the horizontal
    # thickness of its arms, cut flat at the top and bottom like the arms of V.
    middle = np.flatnonzero(v[(top + bottom) // 2] > 133)
    arm = np.flatnonzero(np.diff(middle) > 1)[0] + 1
    edges = np.flatnonzero(v[top] > 133)
    left, right = edges[0], edges[-1] + 1
    samples = 8
    canvas = np.zeros((v.shape[0] * samples, v.shape[1] * samples), np.uint8)
    for a, b in ((left, right - arm), (right - arm, left)):
        corners = [(a, top), (a + arm, top), (b + arm, bottom + 1), (b, bottom + 1)]
        cv2.fillPoly(canvas, [np.round(np.array(corners) * samples).astype(np.int32)], 255)
    x = cv2.resize(canvas, v.shape[::-1], interpolation=cv2.INTER_AREA)
    # M: a wider V between two vertical stems.
    inner = cv2.resize(v, (int(round(v.shape[1] * 1.2)), v.shape[0]), interpolation=cv2.INTER_CUBIC)
    m = inner.copy()
    edges = np.flatnonzero(m[top] > 133)
    for start in (edges[0], edges[-1] + 1 - stem):
        m[top:bottom + 1, start:start + stem] = 255
    # J: U without the upper part of its left stem.
    j = u.copy()
    j[:bottom - int(.35 * (bottom - top)), :u.shape[1] // 2] = 0
    return {"W": w, "X": x, "M": m, "J": j}


def tailed(o, stem):
    """Q: O with a short diagonal tail across its lower right corner."""
    rows = np.flatnonzero(o.max(axis=1) > 133)
    columns = np.flatnonzero(o.max(axis=0) > 133)
    q = np.pad(o, ((0, 0), (0, 3)))
    samples = 8
    canvas = np.zeros((q.shape[0] * samples, q.shape[1] * samples), np.uint8)
    start = (columns[-1] - .3 * (columns[-1] - columns[0]), rows[-1] - 3)
    end = (columns[-1] + 2.5, rows[-1] + 2)
    cv2.line(canvas, tuple(int(round(c * samples)) for c in start), tuple(int(round(c * samples)) for c in end),
             255, int(round(.8 * stem * samples)))
    return np.maximum(q, cv2.resize(canvas, q.shape[::-1], interpolation=cv2.INTER_AREA))


def marked_letters(lines, stem):
    """Compose Á, É, Í, Ó, Ú and Ñ with marks at the height of the diaeresis of Ü."""
    cap = max(c[:, 1].max() for c in lines["U"])
    dots = [c for c in lines["Ü"] if c[:, 1].min() > cap]
    low = min(c[:, 1].min() for c in dots)
    high = max(c[:, 1].max() for c in dots)
    winding = _area(max(lines["U"], key=lambda c: abs(_area(c)))) > 0
    def like(curve):
        return curve if (_area(curve) > 0) == winding else curve[::-1].copy()
    for letter, base in zip("ÁÉÍÓÚ", "AEIOU"):
        left = min(c[:, 0].min() for c in lines[base])
        right = max(c[:, 0].max() for c in lines[base])
        centre = (left + right) / 2
        # An acute accent with the slant of the scoreboard accents and the weight of the strokes.
        acute = np.array([(centre - stem * 1.2, low), (centre + stem * .2, low),
                          (centre + stem * 1.9, high), (centre + stem * .5, high)])
        lines[letter] = lines[base] + [like(acute)]
    left = min(c[:, 0].min() for c in lines["N"])
    right = max(c[:, 0].max() for c in lines["N"])
    t = np.linspace(0, 1, 24)
    xs = left + .15 * (right - left) + t * .7 * (right - left)
    middle = (low + high) / 2
    wave = .35 * (high - low - stem * .8) * np.sin(2 * np.pi * t)
    tilde = np.vstack((np.column_stack((xs, middle + wave + stem * .4)),
                       np.column_stack((xs, middle + wave - stem * .4))[::-1]))
    lines["Ñ"] = lines["N"] + [like(tilde)]


def build(read, output):
    lines, samples = {}, []
    # French uses smaller lettering. Use its samples only for glyphs absent
    # from the full-size reference messages.
    official = [
        ("en", "feverlow", "LUCKY!", 0),
        ("de", "feverhigh", "LUCKY SEVEN!", 0),
        ("de", "feverlow", "GLÜCKSZAHL!", 0),
        ("ja", "feverhigh", "FEVER!!!", 0),
        ("en", "feverhigh", "ALL LUCKY 7S!", -1),
        ("fr", "feverlow", "PORTE-BONHEUR !", 0),
    ]
    masks = {}
    for language, key, text, tracking in official:
        is_fr = language == "fr"
        sx, sy = (1.25, 15 / 13) if is_fr else (1, 1)
        run = strips(read(language, key), text)
        positions = []
        for letter, mask, x, _ in run:
            curve, edge = outlines(mask, sx, sy)
            lines.setdefault(letter, curve)
            if not is_fr:
                masks.setdefault(letter, mask)
            positions.append(x * sx + edge)
        samples.append((text, positions, sx, tracking))

    # The sans-serif I has the same straight edges as the stem of L.
    # Build D from the right curve of O and the straight left side of B.
    # Align both halves on the same grid before tracing the outline.
    fr_masks = {c: m for c, m, _, _ in strips(read("fr", "feverlow"), "PORTE-BONHEUR !")}
    def trimmed(letter):
        m = fr_masks[letter]
        x = np.where(m.max(axis=0) > 133)[0][0]
        return m[:, x-1:]
    o, b = trimmed("O"), trimmed("B")
    d = o.copy()
    cut = o.shape[1] // 2
    # The stem is visible between the two counters of B. Take the top and
    # bottom strokes from the flat half of O. Keep only the stem width
    # from B to avoid copying its central crossbar.
    stem_profile = np.zeros(cut)
    stem_profile[:4] = b[13, :4] / 255
    outer_edge = o.max(axis=1)
    bars = o[:, cut]
    d[:, :cut] = np.rint(np.maximum(
        outer_edge[:, None] * stem_profile,
        bars[:, None] * (np.arange(cut) >= 2),
    )).astype(np.uint8)
    lines["D"], _ = outlines(d, 1.25, 15/13)
    ell = strips(read("en", "feverlow"), "LUCKY!")[0][1]
    i = np.zeros_like(ell)
    i[8:23] = ell[10:11]  # vertical stem with the width of the reference L
    i[7] = np.minimum(i[8], ell[7])
    i[23] = np.minimum(i[22], ell[23])
    lines["I"], _ = outlines(i)
    stem = int(np.count_nonzero(ell[10] > 133))  # the row that also gives the stem of I
    for letter, mask in composed_masks(masks, stem).items():
        lines[letter], _ = outlines(mask)
    lines["Q"], _ = outlines(tailed(o, stem), 1.25, 15/13)
    marked_letters(lines, stem)
    exclamation_width = max(p[:, 0].max() for p in lines["!"])
    lines["¡"] = [np.column_stack((exclamation_width - p[:, 0], 15 - p[:, 1])) for p in lines["!"]]

    letters = sorted(lines)
    widths = {c: max(p[:, 0].max() for p in curves) for c, curves in lines.items()}
    # Fit side bearings to the measured positions in the reference phrases.
    # Rare letters retain the typical bearing of this design.
    n = len(letters)
    matrix, values = [], []
    def equation(pairs, v, weight=1.0):
        row = np.zeros(2 * n + 1)
        for index, coef in pairs:
            row[index] += coef * weight
        matrix.append(row)
        values.append(v * weight)
    for j in range(2*n):
        equation([(j, 1)], 1.7, .8)
    equation([(2*n, 1)], 11, 1)
    for text, pos, sx, tracking in samples:
        visible = [(j, c) for j, c in enumerate(text) if c != " "]
        equation([(letters.index(visible[0][1]), 1)], pos[0] - 4.5*sx, 1)
        for j, ((k, c), (next_k, following)) in enumerate(zip(visible, visible[1:])):
            gaps = next_k - k - 1
            v = pos[j+1] - pos[j] - widths[c] - (1 + gaps) * tracking
            equation([(n + letters.index(c), 1), (letters.index(following), 1), (2*n, gaps)], v,
                     .65 if sx != 1 else 1)
    bearings = np.linalg.lstsq(np.stack(matrix), values, rcond=None)[0]
    # Drawn letters take the side bearings of the letter they were drawn from.
    for c, ref in (("I", "H"), ("D", "B"), ("W", "V"), ("X", "V"), ("M", "N"), ("J", "U"), ("Q", "O"),
                   ("Á", "A"), ("É", "E"), ("Í", "I"), ("Ó", "O"), ("Ú", "U"), ("Ñ", "N")):
        bearings[letters.index(c)] = bearings[letters.index(ref)]
        bearings[n+letters.index(c)] = bearings[n+letters.index(ref)]
    bearings[letters.index("¡")] = bearings[n+letters.index("!")]
    bearings[n+letters.index("¡")] = bearings[letters.index("!")]
    names = {c: "uni%04X" % ord(c) for c in letters}
    glyphs = {".notdef": TTGlyphPen(None).glyph(), "space": TTGlyphPen(None).glyph()}
    metrics = {".notdef": (500, 0), "space": (round(bearings[-1]*UNITS), 0)}
    for k, c in enumerate(letters):
        pen = TTGlyphPen(None)
        bearing = bearings[k]
        for curve in lines[c]:
            xy = np.rint((curve + (bearing, 0)) * UNITS).astype(int).tolist()
            pen.moveTo(tuple(xy[0]))
            for point in xy[1:]:
                pen.lineTo(tuple(point))
            pen.closePath()
        glyphs[names[c]] = pen.glyph()
        metrics[names[c]] = (round((bearing + widths[c] + bearings[n+k])*UNITS), round(bearing*UNITS))
    font = FontBuilder(32 * UNITS, isTTF=True)
    font.setupGlyphOrder(list(glyphs))
    font.setupCharacterMap({32: "space", **{ord(c): name for c, name in names.items()}})
    font.setupGlyf(glyphs)
    font.setupHorizontalMetrics(metrics)
    font.setupHorizontalHeader(ascent=24*UNITS, descent=-8*UNITS)
    # The family name is part of the generated font file; keep it unchanged.
    font.setupNameTable({"familyName": "Evercold ES Avisos", "styleName": "Regular",
                         "psName": "EvercoldES-Avisos", "fullName": "Evercold ES Avisos"})
    font.setupOS2(sTypoAscender=24*UNITS, sTypoDescender=-8*UNITS, usWinAscent=24*UNITS, usWinDescent=8*UNITS)
    font.setupPost()
    font.setupMaxp()
    # Fix the timestamp for byte-for-byte reproduction.
    font.font.recalcTimestamp = False
    font.updateHead(created=3786912000, modified=3786912000)
    output.parent.mkdir(exist_ok=True, parents=True)
    font.save(output)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("copy", type=Path)
    cli.add_argument("--output", type=independent_path, default=OUTPUT)
    args = cli.parse_args()
    textures = runpy.run_path(str(ROOT / "build-labels.py"))["ReferenceTextures"](args.copy)
    build(textures, args.output)
