"""Reconstruct the scoreboard alphabet from the reference labels in a benchmark copy.

Build a TrueType subset with outlines, advances, kerning and accents. HarfBuzz
shapes complete lines, including spaces, using these metrics.
Usage: python tools/uppercase_labels.py BENCHMARK_COPY [--output FONT_FILE]
"""
import argparse
from pathlib import Path
import runpy

import cv2
import numpy as np

from paths import ASSETS, independent_path
from typography import Style, compose_line


ROOT = Path(__file__).resolve().parent
FONT = "ScoreboardGeometric-Regular.ttf"
UNITS = 80  # one pixel in the 20 px reference atlas corresponds to 80 design units
BASELINE = 18.5
THRESHOLD = 121
SCALE = 32

# Reference labels with legible, separable letters. Reserve whole phrases in
# each of the three languages to measure the fit on text unseen by the model.
REFERENCES = (
    ("en", "spec_1", "MAXIMUM"), ("en", "spec_2", "HIGH (DESKTOP)"),
    ("en", "spec_3", "HIGH (LAPTOP)"), ("en", "spec_4", "STANDARD (DESKTOP)"),
    ("en", "spec_6", "PRESET 1"), ("en", "spec_7", "PRESET 2"),
    ("en", "spec_8", "PRESET 3"), ("en", "spec_9", "CUSTOM"),
    ("en", "loadingtime", "LOADING TIMES BY SCENE"),
    ("fr", "spec_2", "ÉLEVÉS (PC DE BUREAU)"), ("fr", "spec_6", "ENREGISTRÉS 1"),
    ("fr", "spec_9", "PERSONNALISÉS"), ("fr", "loadingtime", "TEMPS DE CHARGEMENT"),
    ("de", "spec_3", "HOCH (NOTEBOOK)"),
    ("de", "spec_4", "MITTEL (DESKTOP)"),
    ("de", "spec_9", "BENUTZERDEFINIERT"), ("de", "loadingtime", "LADEZEIT"),
    ("en", "score", "SCORE:"), ("de", "score", "PUNKTZAHL:"),
)


def _runs(row):
    changes = np.diff(np.pad(row.astype(np.int8), 1))
    return list(zip(np.flatnonzero(changes == 1), np.flatnonzero(changes == -1)))


def _outline(mask, span, scale=1.0, baseline=BASELINE):
    """Convert a glyph coverage contour into an outline at subpixel precision."""
    left, right = span
    layer = cv2.resize(mask[:, left:right], None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_CUBIC)
    contours, _ = cv2.findContours((layer >= THRESHOLD).astype('uint8'), cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    contours = [cv2.approxPolyDP(c, SCALE * .055, True)[:, 0].astype(float)
                for c in contours if cv2.contourArea(c) > SCALE**2 * .12]
    origin = min(c[:, 0].min() for c in contours)
    for c in contours:
        c[:, 0] = ((c[:, 0] - origin) / SCALE) * scale
        c[:, 1] = (baseline - (c[:, 1] + .5) / SCALE) * scale
    return contours, float(left + (origin + .5) / SCALE)


def _read_samples(read, extract):
    profiles, rows = {}, []
    for language, key, text in REFERENCES:
        score = key == "score"
        m = np.asarray(extract(read(language, key), "score" if score else "spec"))
        projection = m.max(0)
        letters = text.replace(" ", "")
        for level in range(104, 210):
            runs = _runs(projection > level)
            if len(runs) == len(letters):
                break
        else:
            raise ValueError(f"Cannot recognise the outlines of {language}/{key}")
        points = []
        for i, (letter, (x0, x1)) in enumerate(zip(letters, runs)):
            left = (runs[i-1][1] + x0) // 2 if i else max(0, x0-3)
            right = (runs[i+1][0] + x1 + 1) // 2 if i+1 < len(runs) else min(m.shape[1], x1+3)
            contours, position = _outline(m, (left, right))
            if score:
                # The heading enlarges the same design from 20 to 22.8 px.
                position = 5 + (position - 4.2)/1.14
            points.append(position)
            if not score:
                profiles.setdefault(letter, contours)
        # The French “ÉLEVÉS…” label uses the same outlines with approximately
        # one pixel less space between letters. Undo that compression before
        # estimating the common spacing.
        if (language, key) == ("fr", "spec_2"):
            points = [x + 1.1 * i for x, i in zip(points, (i for i,c in enumerate(text) if c != " "))]
        rows.append((text, points))

    # J occurs only in “CONFIGURATION ACTUELLE DU JEU”, which the French reference
    # scales down to fit 388 px. Restore it to the standard size.
    m = np.asarray(extract(read("fr", "spec_11"), "spec"))
    j, _ = _outline(m, (336, 351), scale=1.36, baseline=17.2)
    profiles["J"] = j
    # The heading has a different height and origin. Take only the colon from it.
    m = np.asarray(extract(read("en", "score"), "score"))
    profiles[":"], _ = _outline(m, (134, 143), scale=1/1.14, baseline=23.2)
    return profiles, rows


def _metrics(profiles, rows):
    widths = {c: max(cont[:, 0].max() for cont in contours) for c, contours in profiles.items()}
    letters = sorted(profiles.keys() | {" "})
    pairs = sorted({pair for text, _ in rows for pair in zip(text, text[1:])})
    variables = [("advance", c) for c in letters] + [("bearing", c) for c in profiles] + [("pair", p) for p in pairs]
    indices = {k: i for i, k in enumerate(variables)}
    lhs, values = [], []
    def measure(coef, value, weight):
        x = np.zeros(len(variables))
        for k, v in coef.items():
            x[indices[k]] = v * weight
        lhs.append(x)
        values.append(value * weight)
    # Measure each letter's edge in absolute texture coordinates. Penalise kerning
    # adjustments so only those supported by the reference labels survive.
    for text, points in rows:
        prefix = {}
        it = iter(points)
        for i, letter in enumerate(text):
            if letter != " ":
                measure({**prefix, ("bearing", letter): 1}, next(it) - 5, 1)
            prefix[("advance", letter)] = prefix.get(("advance", letter), 0) + 1
            if i+1 < len(text):
                pair = ("pair", (letter, text[i+1]))
                prefix[pair] = prefix.get(pair, 0) + 1
    for c in letters:
        measure({("advance", c): 1}, 10.1 if c == " " else widths[c] + 2.7, 1)
        if c != " ":
            measure({("bearing", c): 1}, 1.5, 1.25)
    for pair in pairs:
        measure({("pair", pair): 1}, 0, 1.8)
    sol = np.linalg.lstsq(np.array(lhs), np.array(values), rcond=None)[0]
    return {kind: {c: float(sol[i]) for i, (t, c) in enumerate(variables) if t == kind}
            for kind in ("advance", "bearing", "pair")}


def _area(contour):
    x, y = contour[:, 0], contour[:, 1]
    return float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) / 2


def _like(contour, model):
    """Give a new contour the winding of an outer contour of the font."""
    return contour if (_area(contour) > 0) == (_area(model) > 0) else contour[::-1].copy()


def _extent(contours, axis):
    return min(c[:, axis].min() for c in contours), max(c[:, axis].max() for c in contours)


def spanish_letters(profiles, metrics):
    """Compose Ñ, Ü, Q and W, which no reference label shows, from letters of the same design."""
    def outer(letter):
        return max(profiles[letter], key=lambda c: abs(_area(c)))
    def copy_metrics(letter, base, extra=0.0):
        metrics["bearing"][letter] = metrics["bearing"][base]
        metrics["advance"][letter] = metrics["advance"][base] + extra
    acute = max(profiles["É"], key=lambda c: c[:, 1].min())
    mark_low, mark_high = acute[:, 1].min(), acute[:, 1].max()
    stroke = np.subtract(*_extent(profiles["I"], 0)[::-1])
    # Ü: the two dots of the colon at the height of the accents.
    dots = sorted(profiles[":"], key=lambda c: c[:, 1].min())[:1] * 2
    left, right = _extent(profiles["U"], 0)
    marks = []
    for dot, x in zip(dots, (left + .28 * (right - left), left + .72 * (right - left))):
        d = dot.copy()
        d[:, 0] += x - (d[:, 0].min() + d[:, 0].max()) / 2
        d[:, 1] += (mark_low + mark_high) / 2 - (d[:, 1].min() + d[:, 1].max()) / 2
        marks.append(d)
    profiles["Ü"] = profiles["U"] + marks
    copy_metrics("Ü", "U")
    # Ñ: a wave with the weight of the strokes, between the heights of the accents.
    left, right = _extent(profiles["N"], 0)
    t = np.linspace(0, 1, 24)
    xs = left + .12 * (right - left) + t * .76 * (right - left)
    middle = (mark_low + mark_high) / 2
    wave = .5 * (mark_high - mark_low - stroke) * np.sin(2 * np.pi * t)
    tilde = np.vstack((np.column_stack((xs, middle + wave + stroke / 2)),
                       np.column_stack((xs, middle + wave - stroke / 2))[::-1]))
    profiles["Ñ"] = profiles["N"] + [_like(tilde, outer("N"))]
    copy_metrics("Ñ", "N")
    # W: two V placed so that their inner arms meet at the cap height.
    left, right = _extent(profiles["V"], 0)
    shift = right - left - stroke
    second = [c + (shift, 0) for c in profiles["V"]]
    profiles["W"] = profiles["V"] + second
    copy_metrics("W", "V", shift)
    # Q: O with a short diagonal tail across its lower right corner.
    left, right = _extent(profiles["O"], 0)
    _, bottom = None, _extent(profiles["O"], 1)[0]
    start = np.array([right - .3 * (right - left), bottom + 2.5])
    end = np.array([right + 1.6, bottom - 1.6])
    normal = np.array([end[1] - start[1], start[0] - end[0]])
    normal *= stroke / 2 / np.hypot(*normal)
    tail = np.array([start + normal, end + normal, end - normal, start - normal])
    profiles["Q"] = profiles["O"] + [_like(tail, outer("O"))]
    copy_metrics("Q", "O")


def build_font(read, extract, output):
    from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
    from fontTools.fontBuilder import FontBuilder
    from fontTools.pens.ttGlyphPen import TTGlyphPen

    profiles, rows = _read_samples(read, extract)
    metrics = _metrics(profiles, rows)
    # Reuse the acute accent from É, centred over each target vowel.
    acute = max(profiles["É"], key=lambda cont: cont[:,1].min())
    for letter, base in zip("ÁÍÓÚ", "AIOU"):
        contours = profiles[base]
        width = max(c[:,0].max() for c in contours)
        accent = acute.copy()
        accent[:,0] += width/2 - (accent[:,0].max() + accent[:,0].min())/2
        profiles[letter] = contours + [accent]
        for kind in ("bearing", "advance"):
            metrics[kind][letter] = metrics[kind][base]
    spanish_letters(profiles, metrics)

    names = {c: f"uni{ord(c):04X}" for c in list(profiles) + [" "]}
    glyphs = {".notdef": TTGlyphPen(None).glyph(), names[" "]: TTGlyphPen(None).glyph()}
    def u(x):
        return int(round(x * UNITS))
    hmtx = {".notdef": (u(12),0), names[" "]: (u(metrics["advance"][" "]),0)}
    for letter, contours in profiles.items():
        bearing = metrics["bearing"][letter]
        pen = TTGlyphPen(None)
        for contour in contours:
            points = [(u(x + bearing), u(y)) for x,y in reversed(contour)]
            pen.moveTo(points[0])
            for point in points[1:]:
                pen.lineTo(point)
            pen.closePath()
        glyphs[names[letter]] = pen.glyph()
        # BLAS implementations can return values just above or below a half-unit
        # tie. Remove numerical noise before rounding the advance.
        advance = round(metrics["advance"][letter] * UNITS, 8)
        hmtx[names[letter]] = (round(advance), u(bearing))
    font = FontBuilder(20*UNITS, isTTF=True)
    font.setupGlyphOrder(list(glyphs))
    font.setupCharacterMap({ord(c): n for c,n in names.items()})
    font.setupGlyf(glyphs)
    font.setupHorizontalMetrics(hmtx)
    font.setupHorizontalHeader(ascent=u(20), descent=-u(6))
    # The family name is part of the generated font file; keep it unchanged.
    font.setupNameTable({"familyName":"Marcador geométrico ES", "styleName":"Regular",
                         "uniqueFontIdentifier":"MarcadorGeometricoES-1", "fullName":"Marcador geométrico ES",
                         "psName":"MarcadorGeometricoES"})
    font.setupOS2(sTypoAscender=u(20), sTypoDescender=-u(6), usWinAscent=u(20), usWinDescent=u(6))
    font.setupPost()
    adjustments = []
    equivalents = dict(zip("ÁÉÍÓÚÑÜQW", "AEIOUNUOV"))
    for a in names:
        for b in names:
            pair = (a,b)
            substitute = (equivalents.get(a,a),equivalents.get(b,b))
            kern = metrics["pair"].get(pair, metrics["pair"].get(substitute,0))
            if abs(kern) > .05:
                adjustments.append(f"pos {names[a]} {names[b]} {u(kern)};")
    addOpenTypeFeaturesFromString(font.font, "feature kern {\n" + "\n".join(adjustments) + "\n} kern;")
    font.font.recalcTimestamp = False
    font.updateHead(created=2082844800, modified=2082844800)
    output.parent.mkdir(parents=True, exist_ok=True)
    font.save(output)


def uppercase_mask(key, text, language="es", canvas=None):
    """Render an entire line with a margin around the ink for the glow."""
    score = key == "score"
    height = 32 if score else 24
    if canvas is not None and canvas[1] != height:
        raise ValueError(f"Unexpected height for {key}: {canvas}")
    px, baseline, left = (22.8, 23.2, 4.2) if score else (20, BASELINE, 5)
    style = Style(FONT, px, samples=4, hinting=False)
    line = compose_line(text, style, (1024, height), baseline, left=left, language=language)
    ink = np.asarray(line)
    _, x = np.nonzero(ink > 5)
    width = (int(x.max())+1 + 5 + 3) & ~3
    # Maximum Western texture widths for each part of the scoreboard.
    # The labels must also fit the approximately 472 px panel at 1080p.
    limit = canvas[0] if canvas else {"loadingtime": 432, "score": 240}.get(key, 388)
    if int(x.max())+1 + (2 if canvas else 5) > limit:
        # Official presets allow up to 388 px. First tighten tracking as in
        # the French labels. If that still leaves an overrun, scale the entire
        # inscription to fit.
        ink_width = int(x.max()) + 1
        excess = max(0, ink_width + 5 - limit)
        tracking = -min(1.1, excess / max(1,len(text)-1))
        scale = min(1., (limit - left - 5 - tracking * (len(text)-1)) / max(1, ink_width - left))
        scale_y = scale if scale < .85 else 1.
        style = Style(FONT, px*scale_y, scale/scale_y, tracking, hinting=False)
        line = compose_line(text, style, (1024,height), height/2 + (baseline-height/2)*scale_y,
                            left=left, language=language)
        width = limit
    if canvas:
        width = canvas[0]
    if np.asarray(line)[:, width:].max(initial=0) > 5:
        raise ValueError(f"Ink outside the texture of {key}: {text}")
    return line.crop((0,0,width,height))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("copy", type=Path)
    cli.add_argument("--output", type=independent_path, default=ASSETS / "fonts" / FONT)
    args = cli.parse_args()
    labels = runpy.run_path(str(ROOT/"build-labels.py"))
    build_font(labels["ReferenceTextures"](args.copy), labels["ink_mask"], args.output)
